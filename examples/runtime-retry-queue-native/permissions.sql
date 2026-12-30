-- Disposable lab only. Install the existing retry schema as retry_owner first.
-- Keep internal functions inaccessible; explicit pg_temp last prevents object shadowing.
REVOKE ALL ON SCHEMA retry_lab FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA retry_lab FROM PUBLIC;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA retry_lab FROM PUBLIC;
ALTER FUNCTION retry_lab.enqueue(text,text,timestamptz) SET search_path TO pg_catalog,retry_lab,pg_temp;
ALTER FUNCTION retry_lab.claim(text,text,timestamptz) SET search_path TO pg_catalog,retry_lab,pg_temp;
ALTER FUNCTION retry_lab.settle(text,text,text,timestamptz,text,text,text,integer) SET search_path TO pg_catalog,retry_lab,pg_temp;
ALTER FUNCTION retry_lab.finish(text,text,text,timestamptz,text,text,text,integer) SET search_path TO pg_catalog,retry_lab,pg_temp;
ALTER FUNCTION retry_lab.expire(text,text,text,timestamptz) SET search_path TO pg_catalog,retry_lab,pg_temp;
ALTER FUNCTION retry_lab.recover(text,text,text,timestamptz) SET search_path TO pg_catalog,retry_lab,pg_temp;
SET ROLE retry_owner;
CREATE FUNCTION retry_lab.api_enqueue(p_job text,p_mode text,p_at timestamptz) RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,retry_lab,pg_temp
AS $$ SELECT retry_lab.enqueue(p_job,p_mode,p_at) $$;
CREATE FUNCTION retry_lab.api_claim(p_lease text,p_at timestamptz) RETURNS jsonb
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,retry_lab,pg_temp
AS $$ SELECT retry_lab.claim(session_user::text,p_lease,p_at) $$;
CREATE FUNCTION retry_lab.api_finish(p_job text,p_lease text,p_at timestamptz,p_kind text,p_error text,p_outcome text,p_retry_after integer) RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,retry_lab,pg_temp
AS $$ SELECT retry_lab.finish(p_job,p_lease,session_user::text,p_at,p_kind,p_error,p_outcome,p_retry_after) $$;
CREATE FUNCTION retry_lab.api_expire(p_job text,p_lease text,p_worker text,p_at timestamptz) RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,retry_lab,pg_temp
AS $$ SELECT retry_lab.expire(p_job,p_lease,p_worker,p_at) $$;
CREATE FUNCTION retry_lab.api_recover(p_job text,p_approval text,p_reconciliation text,p_at timestamptz) RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,retry_lab,pg_temp
AS $$ SELECT retry_lab.recover(p_job,p_approval,p_reconciliation,p_at) $$;
RESET ROLE;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA retry_lab FROM PUBLIC;
GRANT USAGE ON SCHEMA retry_lab TO retry_submit,retryworkera,retryworkerb,retry_reaper,retry_recover;
GRANT EXECUTE ON FUNCTION retry_lab.api_enqueue(text,text,timestamptz) TO retry_submit;
GRANT EXECUTE ON FUNCTION retry_lab.api_claim(text,timestamptz), retry_lab.api_finish(text,text,timestamptz,text,text,text,integer) TO retryworkera,retryworkerb;
GRANT EXECUTE ON FUNCTION retry_lab.api_expire(text,text,text,timestamptz) TO retry_reaper;
GRANT EXECUTE ON FUNCTION retry_lab.api_recover(text,text,text,timestamptz) TO retry_recover;
