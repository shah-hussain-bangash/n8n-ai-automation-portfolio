-- Apply after native outbox and dead-letter review schemas. Replace only evidence lookup.
BEGIN;
CREATE OR REPLACE FUNCTION rate_lab.request_review(p_source text,p_event text,p_action text,p_reason text) RETURNS uuid
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; job rate_lab.outbox%ROWTYPE; rid uuid; seen boolean; matched boolean;
BEGIN
 IF p_source IS NULL OR p_source NOT IN ('crm','seo','support') OR p_event IS NULL OR p_event !~ '^[a-z][a-z0-9-]{0,63}$'
 OR p_action IS NULL OR p_reason IS NULL OR NOT ((p_action='replay' AND p_reason='dependency_recovered') OR (p_action='reconcile' AND p_reason='verified_receipt'))
 THEN RAISE EXCEPTION 'invalid review request'; END IF;
 t:=rate_lab.worker_now();
 SELECT * INTO STRICT job FROM rate_lab.outbox WHERE source=p_source AND event_id=p_event FOR UPDATE;
 IF job.state<>'dead' OR job.replay_count<>0 THEN RAISE EXCEPTION 'review not eligible'; END IF;
 SELECT EXISTS(SELECT 1 FROM webhook_lab.receipt WHERE source=p_source AND event_id=p_event),
 EXISTS(SELECT 1 FROM webhook_lab.receipt e JOIN rate_lab.receipt r ON e.source=r.source AND e.event_id=r.event_id AND e.body_sha256=r.digest WHERE e.source=p_source AND e.event_id=p_event)
 INTO seen,matched;
 IF (p_action='replay' AND seen) OR (p_action='reconcile' AND NOT matched) THEN RAISE EXCEPTION 'review action not supported by evidence'; END IF;
 INSERT INTO rate_lab.review_request(source,event_id,action,reason,requested_by,requested_at,expires_at)
 VALUES(p_source,p_event,p_action,p_reason,session_user,t,t+10) RETURNING id INTO rid;
 INSERT INTO rate_lab.review_audit(request_id,event,actor,happened_at,prior_attempts) VALUES(rid,'requested',session_user,t,job.attempts);
 RETURN rid;
END $$;
CREATE OR REPLACE FUNCTION rate_lab.execute_review(p_id uuid) RETURNS text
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
 SELECT EXISTS(SELECT 1 FROM webhook_lab.receipt WHERE source=q.source AND event_id=q.event_id),
 EXISTS(SELECT 1 FROM webhook_lab.receipt e JOIN rate_lab.receipt r ON e.source=r.source AND e.event_id=r.event_id AND e.body_sha256=r.digest WHERE e.source=q.source AND e.event_id=q.event_id)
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
COMMIT;
