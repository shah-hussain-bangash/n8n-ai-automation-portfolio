-- Isolated reference schema: do not run on production. No external delivery.
BEGIN;
CREATE TABLE audit_checkpoint(singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton), version integer NOT NULL CHECK(version>=0), as_of text);
INSERT INTO audit_checkpoint VALUES(true,0,NULL);
CREATE TABLE audit_batch(batch_id text PRIMARY KEY CHECK(batch_id ~ '^batch-[0-9]{1,8}$'), fingerprint text NOT NULL, version integer NOT NULL UNIQUE);
CREATE TABLE audit_event(event_id text PRIMARY KEY CHECK(event_id ~ '^evt-[0-9]{1,8}$'), service text NOT NULL, signal text NOT NULL, status text NOT NULL CHECK(status IN ('fail','ok')), occurred_at text NOT NULL, batch_id text NOT NULL REFERENCES audit_batch(batch_id),
 CHECK ((service='n8n' AND signal IN ('availability','execution')) OR (service='postgres' AND signal IN ('availability','backup')) OR (service='edge' AND signal IN ('availability','security'))));
CREATE TABLE alert_outbox(alert_id text PRIMARY KEY, incident_id text NOT NULL CHECK(incident_id ~ '^incident-evt-[0-9]{1,8}$'), service text NOT NULL, signal text NOT NULL, severity text NOT NULL CHECK(severity IN ('P1','P2')), transition text NOT NULL CHECK(transition IN ('opened','resolved')), occurred_at text NOT NULL, batch_id text NOT NULL REFERENCES audit_batch(batch_id),
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','leased','sent','dead')), attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3), due_at timestamptz NOT NULL, lease_owner text, lease_until timestamptz, receipt text UNIQUE, UNIQUE(incident_id,transition));
CREATE TABLE fixture_receiver(alert_id text PRIMARY KEY REFERENCES alert_outbox(alert_id), receipt text NOT NULL UNIQUE);
CREATE TABLE escalation_queue(alert_id text PRIMARY KEY REFERENCES alert_outbox(alert_id), reason text NOT NULL CHECK(reason='attempt_limit'), created_at timestamptz NOT NULL);
CREATE FUNCTION canonical_event(e jsonb) RETURNS jsonb LANGUAGE sql IMMUTABLE AS $$
 SELECT jsonb_build_object('id',e->>'id','service',e->>'service','signal',e->>'signal','status',e->>'status','at',e->>'at')
$$;
CREATE FUNCTION audit_history() RETURNS jsonb LANGUAGE sql VOLATILE AS $$
 SELECT COALESCE(jsonb_agg(jsonb_build_object('id',event_id,'service',service,'signal',signal,'status',status,'at',occurred_at) ORDER BY occurred_at,event_id COLLATE "C"),'[]'::jsonb) FROM audit_event
$$;
CREATE FUNCTION apply_batch(p_id text,p_version integer,p jsonb) RETURNS text LANGUAGE plpgsql AS $$
DECLARE c audit_checkpoint%ROWTYPE; fp text; existing audit_batch%ROWTYPE; e jsonb; a jsonb; ts text; aid text; opened alert_outbox%ROWTYPE;
BEGIN
 IF p_id IS NULL OR p_id !~ '^batch-[0-9]{1,8}$' OR p->>'status' IS DISTINCT FROM 'fixture_evaluated'
    OR p->'notificationEnabled' IS DISTINCT FROM 'false'::jsonb OR p->'productionValidated' IS DISTINCT FROM 'false'::jsonb
    OR jsonb_typeof(p->'auditEvents') IS DISTINCT FROM 'array' OR jsonb_typeof(p->'alerts') IS DISTINCT FROM 'array'
    OR jsonb_typeof(p#>'{checkpoint,history}') IS DISTINCT FROM 'array' THEN RAISE EXCEPTION 'invalid_result'; END IF;
 IF jsonb_array_length(p->'auditEvents')>60 OR jsonb_array_length(p->'alerts')>60 OR jsonb_array_length(p#>'{checkpoint,history}')>500
    OR (p->>'accepted')::int IS DISTINCT FROM jsonb_array_length(p->'auditEvents') THEN RAISE EXCEPTION 'invalid_batch_size'; END IF;
 ts=p#>>'{checkpoint,asOf}';
 IF ts IS NULL OR ts !~ '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$' OR to_char(ts::timestamptz AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.MS"Z"')<>ts THEN RAISE EXCEPTION 'invalid_time'; END IF;
 fp=encode(sha256(convert_to(jsonb_build_object('version',p_version,'result',p)::text,'UTF8')),'hex');
 SELECT * INTO c FROM audit_checkpoint WHERE singleton FOR UPDATE;
 SELECT * INTO existing FROM audit_batch WHERE batch_id=p_id;
 IF FOUND THEN
    IF existing.fingerprint<>fp THEN RAISE EXCEPTION 'conflicting_batch_replay'; END IF;
    RETURN 'duplicate';
 END IF;
 IF p_version IS DISTINCT FROM c.version OR (c.as_of IS NOT NULL AND ts<c.as_of) THEN RAISE EXCEPTION 'stale_checkpoint'; END IF;
 INSERT INTO audit_batch VALUES(p_id,fp,c.version+1);
 FOR e IN SELECT value FROM jsonb_array_elements(p->'auditEvents') LOOP
    IF e IS DISTINCT FROM canonical_event(e) OR e->>'at' IS NULL OR e->>'at' !~ '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$'
       OR to_char((e->>'at')::timestamptz AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.MS"Z"')<>e->>'at'
       OR e->>'at'>ts OR (c.as_of IS NOT NULL AND e->>'at'<=c.as_of) THEN RAISE EXCEPTION 'invalid_audit_projection'; END IF;
    INSERT INTO audit_event VALUES(e->>'id',e->>'service',e->>'signal',e->>'status',e->>'at',p_id);
 END LOOP;
 IF audit_history() IS DISTINCT FROM p#>'{checkpoint,history}' THEN RAISE EXCEPTION 'checkpoint_history_mismatch'; END IF;
 FOR a IN SELECT value FROM jsonb_array_elements(p->'alerts') LOOP
    IF a IS DISTINCT FROM jsonb_build_object('incidentId',a->>'incidentId','service',a->>'service','signal',a->>'signal','severity',a->>'severity','transition',a->>'transition','at',a->>'at','delivery','suppressed_fixture')
       OR a->>'transition' NOT IN ('opened','resolved') OR a->>'severity' IS DISTINCT FROM (CASE WHEN a->>'service'='n8n' AND a->>'signal'='execution' THEN 'P2' ELSE 'P1' END)
       OR NOT EXISTS(SELECT 1 FROM audit_event WHERE batch_id=p_id AND service=a->>'service' AND signal=a->>'signal' AND occurred_at=a->>'at' AND status=CASE WHEN a->>'transition'='opened' THEN 'fail' ELSE 'ok' END)
       THEN RAISE EXCEPTION 'invalid_alert_projection'; END IF;
    IF a->>'transition'='opened' THEN
       IF NOT EXISTS(SELECT 1 FROM audit_event WHERE batch_id=p_id AND 'incident-'||event_id=a->>'incidentId' AND service=a->>'service' AND signal=a->>'signal' AND status='fail' AND occurred_at=a->>'at') THEN RAISE EXCEPTION 'invalid_opening_event'; END IF;
    ELSE
       SELECT * INTO opened FROM alert_outbox WHERE incident_id=a->>'incidentId' AND transition='opened';
       IF NOT FOUND OR opened.service<>a->>'service' OR opened.signal<>a->>'signal' OR opened.occurred_at>a->>'at' THEN RAISE EXCEPTION 'unknown_incident'; END IF;
    END IF;
    aid=(a->>'incidentId')||':'||(a->>'transition');
    INSERT INTO alert_outbox(alert_id,incident_id,service,signal,severity,transition,occurred_at,batch_id,due_at)
      VALUES(aid,a->>'incidentId',a->>'service',a->>'signal',a->>'severity',a->>'transition',a->>'at',p_id,ts::timestamptz);
 END LOOP;
 UPDATE audit_checkpoint SET version=c.version+1,as_of=ts WHERE singleton;
 RETURN 'committed';
END; $$;
CREATE FUNCTION claim_alert(p_worker text,p_now timestamptz) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE rec alert_outbox%ROWTYPE;
BEGIN
 IF p_worker IS NULL OR p_worker !~ '^fixture-worker-[0-9]+$' OR p_now IS NULL THEN RAISE EXCEPTION 'invalid_claim'; END IF;
 WITH expired AS (UPDATE alert_outbox SET state='dead',lease_owner=NULL,lease_until=NULL
     WHERE state='leased' AND lease_until<=p_now AND attempts=3 RETURNING alert_id)
 INSERT INTO escalation_queue SELECT alert_id,'attempt_limit',p_now FROM expired ON CONFLICT DO NOTHING;
 SELECT * INTO rec FROM alert_outbox a WHERE ((a.state='pending' AND a.due_at<=p_now) OR (a.state='leased' AND a.lease_until<=p_now)) AND a.attempts<3
   AND (a.transition='opened' OR EXISTS(SELECT 1 FROM alert_outbox o WHERE o.incident_id=a.incident_id AND o.transition='opened' AND o.state IN ('sent','dead')))
   ORDER BY CASE a.severity WHEN 'P1' THEN 0 ELSE 1 END,a.due_at,a.alert_id FOR UPDATE SKIP LOCKED LIMIT 1;
 IF NOT FOUND THEN RETURN NULL; END IF;
 UPDATE alert_outbox SET state='leased',attempts=rec.attempts+1,lease_owner=p_worker,lease_until=p_now+interval '60 seconds' WHERE alert_id=rec.alert_id RETURNING * INTO rec;
 RETURN jsonb_build_object('alertId',rec.alert_id,'attempt',rec.attempts,'worker',p_worker,'severity',rec.severity);
END; $$;
CREATE FUNCTION fixture_send(p_id text,p_worker text,p_attempt integer,p_now timestamptz) RETURNS text LANGUAGE plpgsql AS $$
DECLARE a alert_outbox%ROWTYPE; r text;
BEGIN
 SELECT * INTO a FROM alert_outbox WHERE alert_id=p_id FOR UPDATE;
 IF NOT FOUND OR a.state<>'leased' OR a.lease_owner IS DISTINCT FROM p_worker OR a.attempts IS DISTINCT FROM p_attempt OR p_now IS NULL OR a.lease_until<=p_now THEN RAISE EXCEPTION 'invalid_or_expired_lease'; END IF;
 INSERT INTO fixture_receiver VALUES(p_id,'fixture-receipt-'||p_id) ON CONFLICT(alert_id) DO NOTHING;
 SELECT receipt INTO r FROM fixture_receiver WHERE alert_id=p_id;RETURN r;
END; $$;
CREATE FUNCTION complete_alert(p_id text,p_worker text,p_attempt integer,p_now timestamptz,p_outcome text,p_receipt text DEFAULT NULL) RETURNS text LANGUAGE plpgsql AS $$
DECLARE a alert_outbox%ROWTYPE;
BEGIN
 SELECT * INTO a FROM alert_outbox WHERE alert_id=p_id FOR UPDATE;
 IF NOT FOUND OR a.state<>'leased' OR a.lease_owner IS DISTINCT FROM p_worker OR a.attempts IS DISTINCT FROM p_attempt OR p_now IS NULL OR a.lease_until<=p_now THEN RAISE EXCEPTION 'invalid_or_expired_lease'; END IF;
 IF p_outcome='sent' THEN
    IF p_receipt IS NULL OR NOT EXISTS(SELECT 1 FROM fixture_receiver WHERE alert_id=p_id AND receipt=p_receipt) THEN RAISE EXCEPTION 'missing_receipt'; END IF;
    UPDATE alert_outbox SET state='sent',receipt=p_receipt,lease_owner=NULL,lease_until=NULL WHERE alert_id=p_id;
    RETURN 'sent';
 ELSIF p_outcome='retry' AND p_receipt IS NULL THEN
    IF a.attempts=3 THEN
       UPDATE alert_outbox SET state='dead',lease_owner=NULL,lease_until=NULL WHERE alert_id=p_id;
       INSERT INTO escalation_queue VALUES(p_id,'attempt_limit',p_now) ON CONFLICT DO NOTHING;
       RETURN 'dead';
    END IF;
    UPDATE alert_outbox SET state='pending',due_at=p_now+make_interval(secs=>60*(2^(a.attempts-1))),lease_owner=NULL,lease_until=NULL WHERE alert_id=p_id;
    RETURN 'retry_scheduled';
 END IF;
 RAISE EXCEPTION 'invalid_outcome';
END; $$;
COMMIT;
