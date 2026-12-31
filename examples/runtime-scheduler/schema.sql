-- Fresh isolated scheduling fixture. No external or production execution.
BEGIN;
CREATE SCHEMA schedule_lab;
REVOKE ALL ON SCHEMA schedule_lab FROM PUBLIC;
CREATE TABLE schedule_lab.clock (
 id integer PRIMARY KEY CHECK(id=1), fixture_now bigint NOT NULL, last_seen bigint NOT NULL
);
INSERT INTO schedule_lab.clock VALUES(1,1798632000,-1);
CREATE TABLE schedule_lab.schedule (
 name text PRIMARY KEY CHECK(name IN ('crm','seo')),
 period_seconds integer NOT NULL CHECK(period_seconds>0), next_due bigint NOT NULL
);
INSERT INTO schedule_lab.schedule VALUES('crm',10,1798632000),('seo',20,1798632000);
CREATE TABLE schedule_lab.run (
 schedule text NOT NULL REFERENCES schedule_lab.schedule(name), due_at bigint NOT NULL,
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','leased','completed','dead')),
 attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
 available_at bigint NOT NULL, token uuid UNIQUE, lease_until bigint, completed_at bigint,
 PRIMARY KEY(schedule,due_at),
 CHECK((state='leased' AND token IS NOT NULL AND lease_until IS NOT NULL)
 OR (state<>'leased' AND token IS NULL AND lease_until IS NULL)),
 CHECK((state='completed')=(completed_at IS NOT NULL))
);
CREATE UNIQUE INDEX one_active_run_per_schedule ON schedule_lab.run(schedule) WHERE state='leased';
CREATE TABLE schedule_lab.skipped (
 schedule text NOT NULL REFERENCES schedule_lab.schedule(name), first_due bigint NOT NULL,
 last_due bigint NOT NULL, slot_count bigint NOT NULL CHECK(slot_count>0), recorded_at bigint NOT NULL,
 PRIMARY KEY(schedule,first_due), CHECK(last_due>=first_due)
);
CREATE TABLE schedule_lab.effect (
 schedule text NOT NULL, due_at bigint NOT NULL, applied_at bigint NOT NULL,
 PRIMARY KEY(schedule,due_at), FOREIGN KEY(schedule,due_at) REFERENCES schedule_lab.run(schedule,due_at)
);
CREATE FUNCTION schedule_lab.now_locked() RETURNS bigint LANGUAGE plpgsql
SET search_path=pg_catalog,schedule_lab AS $$
DECLARE c schedule_lab.clock%ROWTYPE;
BEGIN
 SELECT * INTO STRICT c FROM schedule_lab.clock WHERE id=1 FOR UPDATE;
 IF c.fixture_now<c.last_seen THEN RAISE EXCEPTION 'scheduler clock moved backward'; END IF;
 UPDATE schedule_lab.clock SET last_seen=c.fixture_now WHERE id=1;
 RETURN c.fixture_now;
END $$;
-- Materialize newest due slots up to the per-schedule outstanding capacity of three.
-- Older/overflow slots are explicitly recorded as skipped, not reported as completed.
CREATE FUNCTION schedule_lab.tick() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,schedule_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; s schedule_lab.schedule%ROWTYPE; due bigint; keep bigint; cap bigint; dropped bigint; n bigint:=0; gaps bigint:=0;
BEGIN
 t:=schedule_lab.now_locked();
 FOR s IN SELECT * FROM schedule_lab.schedule ORDER BY name FOR UPDATE LOOP
  IF t>=s.next_due THEN
   due:=(t-s.next_due)/s.period_seconds+1;
   SELECT greatest(0,3-count(*)) INTO cap FROM schedule_lab.run WHERE schedule=s.name AND state IN ('pending','leased');
   keep:=least(due,cap); dropped:=due-keep;
   IF dropped>0 THEN
    INSERT INTO schedule_lab.skipped VALUES(s.name,s.next_due,s.next_due+(dropped-1)*s.period_seconds,dropped,t);
   END IF;
   INSERT INTO schedule_lab.run(schedule,due_at,available_at)
   SELECT s.name,v,t FROM generate_series(s.next_due+dropped*s.period_seconds,s.next_due+(due-1)*s.period_seconds,s.period_seconds::bigint) AS v;
   UPDATE schedule_lab.schedule SET next_due=s.next_due+due*s.period_seconds WHERE name=s.name;
   n:=n+keep; gaps:=gaps+dropped;
  END IF;
 END LOOP;
 RETURN jsonb_build_object('asOf',t,'enqueued',n,'skipped',gaps,'externalDispatch',false);
END $$;
CREATE FUNCTION schedule_lab.claim() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,schedule_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; j schedule_lab.run%ROWTYPE;
BEGIN
 t:=schedule_lab.now_locked();
 UPDATE schedule_lab.run SET state=CASE WHEN attempts=3 THEN 'dead' ELSE 'pending' END,token=NULL,lease_until=NULL
 WHERE state='leased' AND lease_until<=t;
 SELECT * INTO j FROM schedule_lab.run r
 WHERE r.state='pending' AND r.available_at<=t AND r.attempts<3
 AND NOT EXISTS(SELECT 1 FROM schedule_lab.run x WHERE x.schedule=r.schedule AND (x.state='leased' OR (x.state='pending' AND x.due_at<r.due_at)))
 ORDER BY r.due_at,r.schedule LIMIT 1 FOR UPDATE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 UPDATE schedule_lab.run SET state='leased',attempts=attempts+1,token=gen_random_uuid(),lease_until=t+5
 WHERE schedule=j.schedule AND due_at=j.due_at RETURNING * INTO j;
 RETURN jsonb_build_object('schedule',j.schedule,'dueAt',j.due_at,'attempt',j.attempts,'leaseToken',j.token);
END $$;
CREATE FUNCTION schedule_lab.apply(p_token uuid) RETURNS text LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,schedule_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; j schedule_lab.run%ROWTYPE; n integer;
BEGIN
 t:=schedule_lab.now_locked();
 SELECT * INTO j FROM schedule_lab.run WHERE token=p_token AND state='leased' AND lease_until>t FOR UPDATE;
 IF NOT FOUND THEN RETURN 'stale'; END IF;
 INSERT INTO schedule_lab.effect VALUES(j.schedule,j.due_at,t) ON CONFLICT DO NOTHING;
 GET DIAGNOSTICS n=ROW_COUNT; RETURN CASE WHEN n=1 THEN 'applied' ELSE 'duplicate' END;
END $$;
CREATE FUNCTION schedule_lab.complete(p_token uuid,p_outcome text) RETURNS text LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,schedule_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; j schedule_lab.run%ROWTYPE; s text;
BEGIN
 IF p_outcome IS NULL OR p_outcome NOT IN ('success','transient','permanent') THEN RAISE EXCEPTION 'invalid scheduled outcome'; END IF;
 t:=schedule_lab.now_locked();
 SELECT * INTO j FROM schedule_lab.run WHERE token=p_token AND state='leased' AND lease_until>t FOR UPDATE;
 IF NOT FOUND THEN RETURN 'stale'; END IF;
 IF p_outcome='success' THEN
  IF NOT EXISTS(SELECT 1 FROM schedule_lab.effect WHERE schedule=j.schedule AND due_at=j.due_at) THEN RETURN 'unconfirmed'; END IF;
  s:='completed';
 ELSIF p_outcome='permanent' OR j.attempts=3 THEN s:='dead';
 ELSE s:='pending'; END IF;
 UPDATE schedule_lab.run SET state=s,token=NULL,lease_until=NULL,
 available_at=CASE WHEN s='pending' THEN t+2*j.attempts ELSE available_at END,
 completed_at=CASE WHEN s='completed' THEN t ELSE NULL END
 WHERE schedule=j.schedule AND due_at=j.due_at;
 RETURN s;
END $$;
CREATE VIEW schedule_lab.run_history AS SELECT r.schedule,r.due_at,r.state,r.attempts,r.completed_at,e.applied_at
 FROM schedule_lab.run r LEFT JOIN schedule_lab.effect e USING(schedule,due_at);
CREATE VIEW schedule_lab.skipped_history AS SELECT schedule,first_due,last_due,slot_count,recorded_at FROM schedule_lab.skipped;
CREATE VIEW schedule_lab.cursor_history AS SELECT name,period_seconds,next_due FROM schedule_lab.schedule;
REVOKE ALL ON ALL TABLES IN SCHEMA schedule_lab FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA schedule_lab FROM PUBLIC;
GRANT USAGE ON SCHEMA schedule_lab TO fixture_scheduler,fixture_runner,fixture_effect,fixture_schedule_report;
GRANT EXECUTE ON FUNCTION schedule_lab.tick() TO fixture_scheduler;
GRANT EXECUTE ON FUNCTION schedule_lab.claim(),schedule_lab.complete(uuid,text) TO fixture_runner;
GRANT EXECUTE ON FUNCTION schedule_lab.apply(uuid) TO fixture_effect;
GRANT SELECT ON schedule_lab.run_history,schedule_lab.skipped_history,schedule_lab.cursor_history TO fixture_schedule_report;
COMMIT;
