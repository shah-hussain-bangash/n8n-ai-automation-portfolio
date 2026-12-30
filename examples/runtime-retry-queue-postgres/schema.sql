-- Disposable reference schema. Explicit fixture clocks; not a production migration.
CREATE SCHEMA retry_lab;
SET search_path TO retry_lab,pg_catalog;

CREATE TABLE job (
  job_id text PRIMARY KEY CHECK(job_id ~ '^[a-z][a-z0-9-]{0,39}$'),
  mode text NOT NULL CHECK(mode IN ('read_only','idempotent_write','non_idempotent')),
  state text NOT NULL CHECK(state IN ('pending','leased','retry_wait','succeeded','dead_letter','review_required')),
  created_at timestamptz NOT NULL, updated_at timestamptz NOT NULL,
  generation integer NOT NULL DEFAULT 0 CHECK(generation BETWEEN 0 AND 1),
  attempt integer NOT NULL DEFAULT 0 CHECK(attempt BETWEEN 0 AND 3),
  next_at timestamptz, lease_id text, worker text, lease_until timestamptz, reason text,
  CHECK(updated_at>=created_at),
  CHECK((state='leased' AND lease_id IS NOT NULL AND worker IS NOT NULL AND lease_until IS NOT NULL)
     OR (state<>'leased' AND lease_id IS NULL AND worker IS NULL AND lease_until IS NULL)),
  CHECK((state IN ('pending','retry_wait') AND next_at IS NOT NULL)
     OR (state NOT IN ('pending','retry_wait') AND next_at IS NULL))
);
CREATE INDEX job_due_idx ON job(next_at,job_id) WHERE state IN ('pending','retry_wait');
CREATE INDEX job_expiry_idx ON job(lease_until) WHERE state='leased';
CREATE TABLE attempt_log (
  lease_id text PRIMARY KEY CHECK(lease_id ~ '^[a-z][a-z0-9-]{0,39}$'),
  job_id text NOT NULL REFERENCES job(job_id), worker text NOT NULL CHECK(worker ~ '^[a-z][a-z0-9-]{0,39}$'),
  generation integer NOT NULL, attempt integer NOT NULL, claimed_at timestamptz NOT NULL,
  lease_until timestamptz NOT NULL, finished_at timestamptz, finish_kind text, error_class text,
  outcome text, retry_after integer, resulting_state text,
  UNIQUE(job_id,generation,attempt),
  CHECK((finished_at IS NULL AND finish_kind IS NULL AND resulting_state IS NULL)
     OR (finished_at IS NOT NULL AND finish_kind IS NOT NULL AND resulting_state IS NOT NULL))
);
CREATE TABLE dead_letter (
  job_id text NOT NULL REFERENCES job(job_id), generation integer NOT NULL,
  state text NOT NULL CHECK(state IN ('dead_letter','review_required')),
  reason text NOT NULL, created_at timestamptz NOT NULL,
  approval_id text UNIQUE, reconciled_at timestamptz, reconciliation text,
  PRIMARY KEY(job_id,generation),
  CHECK((approval_id IS NULL AND reconciled_at IS NULL AND reconciliation IS NULL)
    OR (approval_id IS NOT NULL AND reconciled_at IS NOT NULL AND reconciliation IS NOT NULL))
);
CREATE FUNCTION valid_id(v text) RETURNS boolean LANGUAGE sql IMMUTABLE
SET search_path=pg_catalog AS $$ SELECT coalesce(v ~ '^[a-z][a-z0-9-]{0,39}$',false) $$;
CREATE FUNCTION valid_clock(v timestamptz) RETURNS boolean LANGUAGE sql IMMUTABLE
SET search_path=pg_catalog AS $$ SELECT coalesce(isfinite(v) AND v >= '2000-01-01 00:00:00+00'::timestamptz AND v < '2100-01-01 00:00:00+00'::timestamptz,false) $$;

CREATE FUNCTION enqueue(p_job text,p_mode text,p_at timestamptz) RETURNS text LANGUAGE plpgsql
SET search_path=retry_lab,pg_catalog AS $$
DECLARE j job%ROWTYPE;
BEGIN
 IF NOT valid_id(p_job) OR p_mode IS NULL OR p_mode NOT IN ('read_only','idempotent_write','non_idempotent') OR NOT valid_clock(p_at) THEN RAISE EXCEPTION 'invalid_enqueue'; END IF;
 INSERT INTO job(job_id,mode,state,created_at,updated_at,next_at)
 VALUES(p_job,p_mode,'pending',p_at,p_at,p_at) ON CONFLICT(job_id) DO NOTHING;
 IF FOUND THEN RETURN 'enqueued'; END IF;
 SELECT * INTO j FROM job WHERE job_id=p_job FOR UPDATE;
 IF j.mode=p_mode AND j.created_at=p_at THEN RETURN 'duplicate'; END IF;
 RAISE EXCEPTION 'conflicting_enqueue';
END $$;

CREATE FUNCTION claim(p_worker text,p_lease text,p_at timestamptz) RETURNS jsonb LANGUAGE plpgsql
SET search_path=retry_lab,pg_catalog AS $$
DECLARE j job%ROWTYPE; a attempt_log%ROWTYPE;
BEGIN
 IF NOT valid_id(p_worker) OR NOT valid_id(p_lease) OR NOT valid_clock(p_at) THEN RAISE EXCEPTION 'invalid_claim'; END IF;
 -- Lease identifiers are permanent fencing tokens, not reusable retry identifiers.
 IF EXISTS(SELECT 1 FROM attempt_log WHERE lease_id=p_lease) THEN RAISE EXCEPTION 'lease_reused'; END IF;
 SELECT * INTO j FROM job WHERE state IN ('pending','retry_wait') AND next_at<=p_at AND updated_at<=p_at AND attempt<3
 ORDER BY next_at,job_id COLLATE "C" LIMIT 1 FOR UPDATE SKIP LOCKED;
 IF NOT FOUND THEN RETURN NULL; END IF;
 INSERT INTO attempt_log(lease_id,job_id,worker,generation,attempt,claimed_at,lease_until)
 VALUES(p_lease,j.job_id,p_worker,j.generation,j.attempt+1,p_at,p_at+interval '120 seconds');
 UPDATE job SET state='leased',attempt=attempt+1,next_at=NULL,lease_id=p_lease,worker=p_worker,
  lease_until=p_at+interval '120 seconds',updated_at=p_at,reason=NULL WHERE job_id=j.job_id RETURNING * INTO j;
 RETURN jsonb_build_object('jobId',j.job_id,'idempotencyKey',j.job_id,'generation',j.generation,
 'attempt',j.attempt,'leaseId',j.lease_id,'worker',j.worker,'leaseUntil',j.lease_until);
END $$;

-- Internal transition; the publicly documented fixture API is enqueue/claim/finish/expire/recover.
CREATE FUNCTION settle(p_job text,p_lease text,p_worker text,p_at timestamptz,p_kind text,
 p_error text,p_outcome text,p_retry_after integer) RETURNS text LANGUAGE plpgsql
SET search_path=retry_lab,pg_catalog AS $$
DECLARE j job%ROWTYPE; a attempt_log%ROWTYPE; target text; why text; due timestamptz;
BEGIN
 IF NOT valid_id(p_job) OR NOT valid_id(p_lease) OR NOT valid_id(p_worker) OR NOT valid_clock(p_at)
 OR p_kind IS NULL OR p_kind NOT IN ('success','failure','expiry')
 OR p_retry_after IS NULL OR p_retry_after NOT BETWEEN 0 AND 3600 THEN RAISE EXCEPTION 'invalid_settlement'; END IF;
 IF p_kind='success' THEN
   IF p_error IS NOT NULL OR p_outcome IS NOT NULL OR p_retry_after<>0 THEN RAISE EXCEPTION 'invalid_success'; END IF;
 ELSIF p_kind='expiry' THEN
   IF p_error IS DISTINCT FROM 'timeout' OR p_outcome IS DISTINCT FROM 'unknown' OR p_retry_after<>0 THEN RAISE EXCEPTION 'invalid_expiry'; END IF;
 ELSE
   IF p_error IS NULL OR p_error NOT IN ('timeout','rate_limited','unavailable','permanent','auth','unknown')
   OR p_outcome IS NULL OR p_outcome NOT IN ('not_applied','unknown')
   OR (p_error<>'rate_limited' AND p_retry_after<>0) THEN RAISE EXCEPTION 'invalid_failure'; END IF;
 END IF;
 SELECT * INTO j FROM job WHERE job_id=p_job FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'unknown_job'; END IF;
 SELECT * INTO a FROM attempt_log WHERE lease_id=p_lease AND job_id=p_job AND worker=p_worker;
 IF NOT FOUND THEN RAISE EXCEPTION 'stale_lease'; END IF;
 IF a.finished_at IS NOT NULL THEN
   IF a.finished_at=p_at AND a.finish_kind=p_kind AND a.error_class IS NOT DISTINCT FROM p_error
      AND a.outcome IS NOT DISTINCT FROM p_outcome AND a.retry_after=p_retry_after THEN RETURN 'duplicate'; END IF;
   RAISE EXCEPTION 'conflicting_or_stale_settlement';
 END IF;
 IF j.state<>'leased' OR j.lease_id IS DISTINCT FROM p_lease OR j.worker IS DISTINCT FROM p_worker
 OR p_at<j.updated_at THEN RAISE EXCEPTION 'stale_lease'; END IF;
 IF (p_kind='expiry' AND p_at<j.lease_until) OR (p_kind<>'expiry' AND p_at>=j.lease_until)
 THEN RAISE EXCEPTION 'lease_clock_invalid'; END IF;
 IF p_kind='success' THEN target='succeeded';why=NULL;
 ELSIF j.mode='non_idempotent' AND p_outcome='unknown' THEN target='review_required';why='ambiguous_outcome';
 ELSIF p_error NOT IN ('timeout','rate_limited','unavailable') THEN target='dead_letter';why=p_error;
 ELSIF j.attempt>=3 THEN target='dead_letter';why='retry_exhausted';
 ELSE target='retry_wait';why=p_error;
   due=p_at+make_interval(secs=>greatest(CASE WHEN j.attempt=1 THEN 60 ELSE 300 END,p_retry_after));
 END IF;
 UPDATE attempt_log SET finished_at=p_at,finish_kind=p_kind,error_class=p_error,outcome=p_outcome,
 retry_after=p_retry_after,resulting_state=target WHERE lease_id=p_lease;
 UPDATE job SET state=target,reason=why,next_at=due,lease_id=NULL,worker=NULL,lease_until=NULL,updated_at=p_at WHERE job_id=p_job;
 IF target IN ('dead_letter','review_required') THEN
   INSERT INTO dead_letter(job_id,generation,state,reason,created_at) VALUES(p_job,j.generation,target,why,p_at);
 END IF;
 RETURN target;
END $$;
CREATE FUNCTION finish(p_job text,p_lease text,p_worker text,p_at timestamptz,p_kind text,p_error text,p_outcome text,p_retry_after integer)
RETURNS text LANGUAGE plpgsql SET search_path=retry_lab,pg_catalog AS $$
BEGIN
 IF p_kind IS NULL OR p_kind NOT IN ('success','failure') THEN RAISE EXCEPTION 'invalid_finish_kind'; END IF;
 RETURN settle(p_job,p_lease,p_worker,p_at,p_kind,p_error,p_outcome,p_retry_after);
END $$;
CREATE FUNCTION expire(p_job text,p_lease text,p_worker text,p_at timestamptz) RETURNS text LANGUAGE sql
SET search_path=retry_lab,pg_catalog AS $$ SELECT settle(p_job,p_lease,p_worker,p_at,'expiry','timeout','unknown',0) $$;

CREATE FUNCTION recover(p_job text,p_approval text,p_reconciliation text,p_at timestamptz) RETURNS text LANGUAGE plpgsql
SET search_path=retry_lab,pg_catalog AS $$
DECLARE j job%ROWTYPE; d dead_letter%ROWTYPE;
BEGIN
 IF NOT valid_id(p_job) OR NOT valid_id(p_approval) OR NOT valid_clock(p_at) OR p_reconciliation IS NULL
 OR p_reconciliation NOT IN ('confirmed_not_applied','safe_idempotent','confirmed_applied') THEN RAISE EXCEPTION 'invalid_recovery'; END IF;
 SELECT * INTO j FROM job WHERE job_id=p_job FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'unknown_job'; END IF;
 SELECT * INTO d FROM dead_letter WHERE approval_id=p_approval;
 IF FOUND THEN
   IF d.job_id=p_job AND d.reconciliation=p_reconciliation AND d.reconciled_at=p_at THEN RETURN 'duplicate'; END IF;
   RAISE EXCEPTION 'approval_reused';
 END IF;
 IF j.state NOT IN ('dead_letter','review_required') OR j.generation>=1 OR p_at<j.updated_at THEN RAISE EXCEPTION 'recovery_not_allowed'; END IF;
 IF j.mode='non_idempotent' AND p_reconciliation='safe_idempotent' THEN RAISE EXCEPTION 'unsafe_recovery'; END IF;
 UPDATE dead_letter SET approval_id=p_approval,reconciled_at=p_at,reconciliation=p_reconciliation
 WHERE job_id=p_job AND generation=j.generation AND approval_id IS NULL;
 IF NOT FOUND THEN RAISE EXCEPTION 'dead_letter_missing'; END IF;
 IF p_reconciliation='confirmed_applied' THEN
   UPDATE job SET state='succeeded',reason='reconciled_applied',updated_at=p_at WHERE job_id=p_job;
   RETURN 'succeeded';
 END IF;
 UPDATE job SET state='pending',generation=generation+1,attempt=0,reason='approved_recovery',next_at=p_at,updated_at=p_at WHERE job_id=p_job;
 RETURN 'pending';
END $$;
-- Deny PUBLIC access; explicit application grants are a separate native connector phase.
REVOKE ALL ON SCHEMA retry_lab FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA retry_lab FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA retry_lab FROM PUBLIC;
