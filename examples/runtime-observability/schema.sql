-- Install after outbox and role-separated review schemas in a fresh private fixture.
BEGIN;
ALTER TABLE rate_lab.outbox ADD COLUMN delivered_at bigint;
CREATE FUNCTION rate_lab.stamp_delivery() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,rate_lab AS $$
BEGIN
 IF NEW.state='delivered' AND OLD.state<>'delivered' THEN
   SELECT COALESCE(fixture_clock,floor(extract(epoch FROM clock_timestamp()))::bigint) INTO STRICT NEW.delivered_at FROM rate_lab.policy WHERE id=1;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER stamp_delivery BEFORE UPDATE ON rate_lab.outbox FOR EACH ROW EXECUTE FUNCTION rate_lab.stamp_delivery();
CREATE TABLE rate_lab.incident (
 kind text PRIMARY KEY CHECK(kind IN ('overdue_unresolved','dead_letter','expired_review','stale_lease')),
 generation integer NOT NULL DEFAULT 0, active boolean NOT NULL DEFAULT false,
 last_count integer NOT NULL DEFAULT 0, opened_at bigint, resolved_at bigint
);
INSERT INTO rate_lab.incident(kind) VALUES('overdue_unresolved'),('dead_letter'),('expired_review'),('stale_lease');
CREATE TABLE rate_lab.alert_transition (
 kind text NOT NULL REFERENCES rate_lab.incident(kind), generation integer NOT NULL,
 event text NOT NULL CHECK(event IN ('opened','resolved')), happened_at bigint NOT NULL,
 observed_count integer NOT NULL,
 PRIMARY KEY(kind,generation,event)
);
-- One aggregate statement, fixed scope keys, no event IDs or hashes.
CREATE FUNCTION rate_lab.ops_snapshot() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; result jsonb;
BEGIN
 t:=rate_lab.worker_now();
 -- Serialize with producers, which hold the policy row through receipt insertion.
 PERFORM 1 FROM rate_lab.policy WHERE id=1 FOR SHARE;
 IF EXISTS(SELECT 1 FROM rate_lab.receipt r LEFT JOIN rate_lab.outbox o USING(source,event_id) WHERE o.source IS NULL) THEN RAISE EXCEPTION 'missing outbox row'; END IF;
 IF EXISTS(SELECT 1 FROM rate_lab.outbox o JOIN rate_lab.receipt r USING(source,event_id)
   WHERE r.received_at>t OR (o.state='delivered' AND (o.delivered_at IS NULL OR o.delivered_at<r.received_at OR o.delivered_at>t)))
 THEN RAISE EXCEPTION 'invalid confirmation clock'; END IF;
 WITH scopes AS (SELECT unnest(ARRAY['all','crm','seo','support']) AS scope),
 measured AS (
 SELECT s.scope,count(r.source)::integer AS accepted,
 count(*) FILTER(WHERE o.state='pending')::integer AS pending,
 count(*) FILTER(WHERE o.state='leased')::integer AS leased,
 count(*) FILTER(WHERE o.state='dead')::integer AS dead,
 count(*) FILTER(WHERE o.state='delivered')::integer AS delivered,
 count(*) FILTER(WHERE o.state<>'delivered' AND t-r.received_at>10)::integer AS overdue,
 count(*) FILTER(WHERE o.state='leased' AND o.lease_until<=t)::integer AS stale,
 count(*) FILTER(WHERE o.state='delivered' OR t-r.received_at>10)::integer AS eligible,
 count(*) FILTER(WHERE o.state='delivered' AND o.delivered_at-r.received_at<=10)::integer AS ontime
 FROM scopes s LEFT JOIN rate_lab.receipt r ON s.scope='all' OR s.scope=r.source
 LEFT JOIN rate_lab.outbox o USING(source,event_id) GROUP BY s.scope
 )
 SELECT jsonb_build_object('asOf',t,'slaSeconds',10,'scopes',jsonb_object_agg(scope,
 jsonb_build_object('accepted',accepted,'pending',pending,'leased',leased,'dead',dead,'delivered',delivered,
 'overdueUnresolved',overdue,'staleLeases',stale,'slaEligible',eligible,'slaOnTime',ontime,
 'slaBreaches',eligible-ontime,'slaBasisPoints',CASE WHEN eligible=0 THEN NULL ELSE (ontime::bigint*10000)/eligible END)),
 'expiredReviews',(SELECT count(*) FROM rate_lab.review_request WHERE state IN ('pending','approved') AND expires_at<=t),
 'pendingReviews',(SELECT count(*) FROM rate_lab.review_request WHERE state IN ('pending','approved') AND expires_at>t))
 INTO result FROM measured;
 RETURN result;
END $$;
CREATE FUNCTION rate_lab.poll_incidents() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE snap jsonb; t bigint; k text; n integer; rowstate rate_lab.incident%ROWTYPE; opened integer:=0; resolved integer:=0;
BEGIN
 snap:=rate_lab.ops_snapshot(); t:=(snap->>'asOf')::bigint;
 FOR k,n IN SELECT * FROM (VALUES
 ('overdue_unresolved',(snap#>>'{scopes,all,overdueUnresolved}')::integer),
 ('dead_letter',(snap#>>'{scopes,all,dead}')::integer),
 ('stale_lease',(snap#>>'{scopes,all,staleLeases}')::integer),
 ('expired_review',(snap->>'expiredReviews')::integer)) AS metrics(kind,amount)
 LOOP
 SELECT * INTO STRICT rowstate FROM rate_lab.incident WHERE kind=k FOR UPDATE;
 IF n>0 AND NOT rowstate.active THEN
   UPDATE rate_lab.incident SET generation=generation+1,active=true,last_count=n,opened_at=t,resolved_at=NULL WHERE kind=k;
   INSERT INTO rate_lab.alert_transition VALUES(k,rowstate.generation+1,'opened',t,n); opened:=opened+1;
 ELSIF n=0 AND rowstate.active THEN
   UPDATE rate_lab.incident SET active=false,last_count=0,resolved_at=t WHERE kind=k;
   INSERT INTO rate_lab.alert_transition VALUES(k,rowstate.generation,'resolved',t,0); resolved:=resolved+1;
 ELSE UPDATE rate_lab.incident SET last_count=n WHERE kind=k;
 END IF;
 END LOOP;
 RETURN jsonb_build_object('metrics',snap,'opened',opened,'resolved',resolved,'externalDispatch',false);
END $$;
CREATE VIEW rate_lab.operational_alerts AS SELECT kind,generation,event,happened_at,observed_count FROM rate_lab.alert_transition;
REVOKE ALL ON rate_lab.incident,rate_lab.alert_transition,rate_lab.operational_alerts FROM PUBLIC,fixture_monitor,fixture_reporter;
REVOKE ALL ON FUNCTION rate_lab.stamp_delivery(),rate_lab.ops_snapshot(),rate_lab.poll_incidents() FROM PUBLIC;
GRANT USAGE ON SCHEMA rate_lab TO fixture_monitor,fixture_reporter;
GRANT EXECUTE ON FUNCTION rate_lab.ops_snapshot() TO fixture_monitor,fixture_reporter;
GRANT EXECUTE ON FUNCTION rate_lab.poll_incidents() TO fixture_monitor;
GRANT SELECT ON rate_lab.operational_alerts TO fixture_reporter;
COMMIT;
