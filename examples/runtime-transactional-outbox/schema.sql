-- Isolated upgrade applied after rate and receipt schemas, with fixture_worker role created.
BEGIN;
CREATE TABLE rate_lab.outbox (
 source text NOT NULL, event_id text NOT NULL,
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','leased','delivered','dead')),
 attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
 available_at bigint NOT NULL, lease_until bigint, token uuid,
 PRIMARY KEY(source,event_id),
 FOREIGN KEY(source,event_id) REFERENCES rate_lab.receipt(source,event_id),
 CHECK((state='leased' AND lease_until IS NOT NULL AND token IS NOT NULL)
 OR (state<>'leased' AND lease_until IS NULL AND token IS NULL))
);
CREATE TABLE rate_lab.worker_clock (id integer PRIMARY KEY CHECK(id=1),last_seen bigint NOT NULL);
INSERT INTO rate_lab.worker_clock VALUES(1,-1);
-- This is a separate simulated destination ledger, not a real external business action.
CREATE TABLE rate_lab.fixture_effect (
 source text NOT NULL,event_id text NOT NULL,digest text NOT NULL,
 PRIMARY KEY(source,event_id),
 FOREIGN KEY(source,event_id) REFERENCES rate_lab.receipt(source,event_id)
);
CREATE FUNCTION rate_lab.enqueue_receipt() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,rate_lab AS $$
BEGIN
 INSERT INTO rate_lab.outbox(source,event_id,available_at) VALUES(NEW.source,NEW.event_id,NEW.received_at);
 RETURN NEW;
END $$;
CREATE TRIGGER enqueue_receipt AFTER INSERT ON rate_lab.receipt FOR EACH ROW EXECUTE FUNCTION rate_lab.enqueue_receipt();
-- All worker operations serialize their short state transitions on a separate row.
CREATE FUNCTION rate_lab.worker_now() RETURNS bigint LANGUAGE plpgsql
SET search_path=pg_catalog,rate_lab AS $$
DECLARE t bigint; prior bigint;
BEGIN
 SELECT last_seen INTO STRICT prior FROM rate_lab.worker_clock WHERE id=1 FOR UPDATE;
 SELECT COALESCE(fixture_clock,floor(extract(epoch FROM clock_timestamp()))::bigint) INTO STRICT t FROM rate_lab.policy WHERE id=1;
 IF t<prior THEN RAISE EXCEPTION 'worker clock moved backward'; END IF;
 UPDATE rate_lab.worker_clock SET last_seen=t WHERE id=1;
 RETURN t;
END $$;
CREATE FUNCTION rate_lab.claim() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; job rate_lab.outbox%ROWTYPE; result jsonb;
BEGIN
 t:=rate_lab.worker_now();
 UPDATE rate_lab.outbox SET state='dead',token=NULL,lease_until=NULL
 WHERE state='leased' AND lease_until<=t AND attempts=3;
 SELECT * INTO job FROM rate_lab.outbox
 WHERE (state='pending' AND available_at<=t OR state='leased' AND lease_until<=t) AND attempts<3
 ORDER BY available_at,source,event_id LIMIT 1 FOR UPDATE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 UPDATE rate_lab.outbox SET state='leased',attempts=attempts+1,lease_until=t+5,token=gen_random_uuid()
 WHERE source=job.source AND event_id=job.event_id RETURNING * INTO job;
 SELECT jsonb_build_object('source',job.source,'eventId',job.event_id,'digest',r.digest,
 'attempt',job.attempts,'leaseUntil',job.lease_until,'token',job.token)
 INTO STRICT result FROM rate_lab.receipt r WHERE r.source=job.source AND r.event_id=job.event_id;
 RETURN result;
END $$;
CREATE FUNCTION rate_lab.apply_fixture(p_token uuid) RETURNS text LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; job rate_lab.outbox%ROWTYPE; d text; existing text;
BEGIN
 t:=rate_lab.worker_now();
 SELECT * INTO job FROM rate_lab.outbox WHERE token=p_token AND state='leased' AND lease_until>t FOR UPDATE;
 IF NOT FOUND THEN RETURN 'stale'; END IF;
 SELECT digest INTO STRICT d FROM rate_lab.receipt WHERE source=job.source AND event_id=job.event_id;
 SELECT digest INTO existing FROM rate_lab.fixture_effect WHERE source=job.source AND event_id=job.event_id;
 IF FOUND THEN
   IF existing<>d THEN RAISE EXCEPTION 'fixture destination conflict'; END IF;
   RETURN 'duplicate';
 END IF;
 INSERT INTO rate_lab.fixture_effect VALUES(job.source,job.event_id,d);
 RETURN 'applied';
END $$;
CREATE FUNCTION rate_lab.finish(p_token uuid,p_outcome text) RETURNS text LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; job rate_lab.outbox%ROWTYPE; next_state text;
BEGIN
 IF p_outcome IS NULL OR p_outcome NOT IN ('success','transient','permanent') THEN RAISE EXCEPTION 'invalid outcome'; END IF;
 t:=rate_lab.worker_now();
 SELECT * INTO job FROM rate_lab.outbox WHERE token=p_token AND state='leased' AND lease_until>t FOR UPDATE;
 IF NOT FOUND THEN RETURN 'stale'; END IF;
 IF p_outcome='success' THEN
   IF NOT EXISTS(SELECT 1 FROM rate_lab.fixture_effect e JOIN rate_lab.receipt r USING(source,event_id,digest)
     WHERE e.source=job.source AND e.event_id=job.event_id) THEN RETURN 'unconfirmed'; END IF;
   next_state:='delivered';
 ELSIF p_outcome='permanent' OR job.attempts=3 THEN next_state:='dead';
 ELSE next_state:='pending'; END IF;
 UPDATE rate_lab.outbox SET state=next_state, token=NULL,lease_until=NULL,
 available_at=CASE WHEN next_state='pending' THEN t+2*job.attempts ELSE available_at END
 WHERE source=job.source AND event_id=job.event_id;
 RETURN next_state;
END $$;
REVOKE ALL ON rate_lab.outbox,rate_lab.worker_clock,rate_lab.fixture_effect FROM PUBLIC,fixture_rate,fixture_worker;
REVOKE ALL ON FUNCTION rate_lab.enqueue_receipt(),rate_lab.worker_now(),rate_lab.claim(),rate_lab.apply_fixture(uuid),rate_lab.finish(uuid,text) FROM PUBLIC;
GRANT USAGE ON SCHEMA rate_lab TO fixture_worker;
GRANT EXECUTE ON FUNCTION rate_lab.claim(),rate_lab.apply_fixture(uuid),rate_lab.finish(uuid,text) TO fixture_worker;
COMMIT;
