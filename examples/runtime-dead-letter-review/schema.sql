-- Install only after transactional-outbox schema in disposable PostgreSQL.
BEGIN;
ALTER TABLE rate_lab.outbox ADD COLUMN replay_count integer NOT NULL DEFAULT 0 CHECK(replay_count BETWEEN 0 AND 1);
CREATE TABLE rate_lab.review_request (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 source text NOT NULL,event_id text NOT NULL,
 action text NOT NULL CHECK(action IN ('replay','reconcile')),
 reason text NOT NULL CHECK(reason IN ('dependency_recovered','verified_receipt')),
 requested_by name NOT NULL, requested_at bigint NOT NULL, expires_at bigint NOT NULL,
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','approved','rejected','expired','executed')),
 decided_by name, executed_by name,
 UNIQUE(source,event_id), FOREIGN KEY(source,event_id) REFERENCES rate_lab.outbox(source,event_id)
);
CREATE TABLE rate_lab.review_audit (
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 request_id uuid NOT NULL REFERENCES rate_lab.review_request(id),
 event text NOT NULL CHECK(event IN ('requested','approved','rejected','expired','replayed','reconciled')),
 actor name NOT NULL, happened_at bigint NOT NULL,
 prior_attempts integer NOT NULL,
 UNIQUE(request_id,event)
);
CREATE FUNCTION rate_lab.request_review(p_source text,p_event text,p_action text,p_reason text) RETURNS uuid
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; job rate_lab.outbox%ROWTYPE; rid uuid; seen boolean; matched boolean;
BEGIN
 IF p_source IS NULL OR p_source NOT IN ('crm','seo','support') OR p_event IS NULL OR p_event !~ '^[a-z][a-z0-9-]{0,63}$'
 OR p_action IS NULL OR p_reason IS NULL OR NOT ((p_action='replay' AND p_reason='dependency_recovered') OR (p_action='reconcile' AND p_reason='verified_receipt'))
 THEN RAISE EXCEPTION 'invalid review request'; END IF;
 t:=rate_lab.worker_now();
 SELECT * INTO STRICT job FROM rate_lab.outbox WHERE source=p_source AND event_id=p_event FOR UPDATE;
 IF job.state<>'dead' OR job.replay_count<>0 THEN RAISE EXCEPTION 'review not eligible'; END IF;
 SELECT EXISTS(SELECT 1 FROM rate_lab.fixture_effect WHERE source=p_source AND event_id=p_event),
 EXISTS(SELECT 1 FROM rate_lab.fixture_effect e JOIN rate_lab.receipt r USING(source,event_id,digest) WHERE e.source=p_source AND e.event_id=p_event)
 INTO seen,matched;
 IF (p_action='replay' AND seen) OR (p_action='reconcile' AND NOT matched) THEN RAISE EXCEPTION 'review action not supported by evidence'; END IF;
 INSERT INTO rate_lab.review_request(source,event_id,action,reason,requested_by,requested_at,expires_at)
 VALUES(p_source,p_event,p_action,p_reason,session_user,t,t+10) RETURNING id INTO rid;
 INSERT INTO rate_lab.review_audit(request_id,event,actor,happened_at,prior_attempts) VALUES(rid,'requested',session_user,t,job.attempts);
 RETURN rid;
END $$;
CREATE FUNCTION rate_lab.decide_review(p_id uuid,p_decision text) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; q rate_lab.review_request%ROWTYPE; outcome text; attempts integer;
BEGIN
 IF p_decision IS NULL OR p_decision NOT IN ('approved','rejected') THEN RAISE EXCEPTION 'invalid decision'; END IF;
 t:=rate_lab.worker_now();
 SELECT * INTO STRICT q FROM rate_lab.review_request WHERE id=p_id FOR UPDATE;
 IF q.requested_by=session_user THEN RAISE EXCEPTION 'self approval denied'; END IF;
 IF q.state<>'pending' THEN RETURN 'already_decided'; END IF;
 outcome:=CASE WHEN t>=q.expires_at THEN 'expired' ELSE p_decision END;
 SELECT o.attempts INTO STRICT attempts FROM rate_lab.outbox o WHERE o.source=q.source AND o.event_id=q.event_id;
 UPDATE rate_lab.review_request SET state=outcome,decided_by=session_user WHERE id=p_id;
 INSERT INTO rate_lab.review_audit(request_id,event,actor,happened_at,prior_attempts) VALUES(p_id,outcome,session_user,t,attempts);
 RETURN outcome;
END $$;
CREATE FUNCTION rate_lab.execute_review(p_id uuid) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; q rate_lab.review_request%ROWTYPE; job rate_lab.outbox%ROWTYPE; seen boolean; matched boolean; outcome text;
BEGIN
 t:=rate_lab.worker_now();
 SELECT * INTO STRICT q FROM rate_lab.review_request WHERE id=p_id FOR UPDATE;
 IF q.requested_by=session_user OR q.decided_by=session_user THEN RAISE EXCEPTION 'separation of duties required'; END IF;
 IF q.state='executed' THEN RETURN 'already_used'; END IF;
 IF q.state NOT IN ('pending','approved') THEN RETURN 'not_approved'; END IF;
 SELECT * INTO STRICT job FROM rate_lab.outbox WHERE source=q.source AND event_id=q.event_id FOR UPDATE;
 IF t>=q.expires_at THEN
   UPDATE rate_lab.review_request SET state='expired' WHERE id=p_id;
   INSERT INTO rate_lab.review_audit(request_id,event,actor,happened_at,prior_attempts) VALUES(p_id,'expired',session_user,t,job.attempts);
   RETURN 'expired';
 END IF;
 IF q.state<>'approved' THEN RETURN 'not_approved'; END IF;
 IF job.state<>'dead' OR job.replay_count<>0 THEN RETURN 'ineligible'; END IF;
 SELECT EXISTS(SELECT 1 FROM rate_lab.fixture_effect WHERE source=q.source AND event_id=q.event_id),
 EXISTS(SELECT 1 FROM rate_lab.fixture_effect e JOIN rate_lab.receipt r USING(source,event_id,digest) WHERE e.source=q.source AND e.event_id=q.event_id)
 INTO seen,matched;
 IF q.action='replay' THEN
   IF seen THEN RETURN 'ineligible'; END IF;
   UPDATE rate_lab.outbox SET state='pending',attempts=0,available_at=t,replay_count=1 WHERE source=q.source AND event_id=q.event_id;
   outcome:='replayed';
 ELSE
   IF NOT matched THEN RETURN 'ineligible'; END IF;
   UPDATE rate_lab.outbox SET state='delivered' WHERE source=q.source AND event_id=q.event_id;
   outcome:='reconciled';
 END IF;
 UPDATE rate_lab.review_request SET state='executed',executed_by=session_user WHERE id=p_id;
 INSERT INTO rate_lab.review_audit(request_id,event,actor,happened_at,prior_attempts) VALUES(p_id,outcome,session_user,t,job.attempts);
 RETURN outcome;
END $$;
CREATE VIEW rate_lab.review_history AS
 SELECT a.seq,q.source,q.event_id,q.action,q.reason,a.event,a.actor,a.happened_at,a.prior_attempts
 FROM rate_lab.review_audit a JOIN rate_lab.review_request q ON q.id=a.request_id;
REVOKE ALL ON rate_lab.review_request,rate_lab.review_audit,rate_lab.review_history FROM PUBLIC,fixture_rate,fixture_worker,fixture_requester,fixture_approver,fixture_executor,fixture_auditor;
REVOKE ALL ON FUNCTION rate_lab.request_review(text,text,text,text),rate_lab.decide_review(uuid,text),rate_lab.execute_review(uuid) FROM PUBLIC;
GRANT USAGE ON SCHEMA rate_lab TO fixture_requester,fixture_approver,fixture_executor,fixture_auditor;
GRANT EXECUTE ON FUNCTION rate_lab.request_review(text,text,text,text) TO fixture_requester;
GRANT EXECUTE ON FUNCTION rate_lab.decide_review(uuid,text) TO fixture_approver;
GRANT EXECUTE ON FUNCTION rate_lab.execute_review(uuid) TO fixture_executor;
GRANT SELECT ON rate_lab.review_history TO fixture_auditor;
COMMIT;
