-- Apply after shared quota, idempotency, outbox and native webhook schemas.
BEGIN;
CREATE FUNCTION webhook_lab.receive_outbox(p_token uuid,p_source text,p_event text,p_digest text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab,webhook_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; job rate_lab.outbox%ROWTYPE; d text;
BEGIN
 t:=rate_lab.worker_now();
 SELECT * INTO job FROM rate_lab.outbox WHERE token=p_token AND state='leased' AND lease_until>t FOR UPDATE;
 IF NOT FOUND THEN RETURN jsonb_build_object('status','stale','source',p_source,'eventId',p_event,'bodySha256',p_digest); END IF;
 SELECT digest INTO STRICT d FROM rate_lab.receipt WHERE source=job.source AND event_id=job.event_id;
 IF p_source IS DISTINCT FROM job.source OR p_event IS DISTINCT FROM job.event_id OR p_digest IS DISTINCT FROM d
 THEN RETURN jsonb_build_object('status','conflict','source',p_source,'eventId',p_event,'bodySha256',p_digest); END IF;
 RETURN webhook_lab.receive(p_source,p_event,p_digest);
END $$;
CREATE OR REPLACE FUNCTION rate_lab.finish(p_token uuid,p_outcome text) RETURNS text LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; job rate_lab.outbox%ROWTYPE; next_state text;
BEGIN
 IF p_outcome IS NULL OR p_outcome NOT IN ('success','transient','permanent') THEN RAISE EXCEPTION 'invalid outcome'; END IF;
 t:=rate_lab.worker_now();
 SELECT * INTO job FROM rate_lab.outbox WHERE token=p_token AND state='leased' AND lease_until>t FOR UPDATE;
 IF NOT FOUND THEN RETURN 'stale'; END IF;
 IF p_outcome='success' THEN
   IF NOT EXISTS(SELECT 1 FROM webhook_lab.receipt e JOIN rate_lab.receipt r ON e.source=r.source AND e.event_id=r.event_id AND e.body_sha256=r.digest
     WHERE e.source=job.source AND e.event_id=job.event_id) THEN RETURN 'unconfirmed'; END IF;
   next_state:='delivered';
 ELSIF p_outcome='permanent' OR job.attempts=3 THEN next_state:='dead';
 ELSE next_state:='pending'; END IF;
 UPDATE rate_lab.outbox SET state=next_state, token=NULL,lease_until=NULL,
 available_at=CASE WHEN next_state='pending' THEN t+2*job.attempts ELSE available_at END
 WHERE source=job.source AND event_id=job.event_id;
 RETURN next_state;
END $$;
REVOKE ALL ON FUNCTION webhook_lab.receive_outbox(uuid,text,text,text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION webhook_lab.receive(text,text,text) FROM fixture_webhook;
GRANT EXECUTE ON FUNCTION webhook_lab.receive_outbox(uuid,text,text,text) TO fixture_webhook;
REVOKE EXECUTE ON FUNCTION rate_lab.apply_fixture(uuid) FROM fixture_worker;
COMMIT;
