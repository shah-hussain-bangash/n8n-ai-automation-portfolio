-- Run as lab administrator after installing the reference schema as audit_owner.
REVOKE ALL ON SCHEMA audit_lab FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA audit_lab FROM PUBLIC;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA audit_lab FROM PUBLIC;
GRANT USAGE ON SCHEMA audit_lab TO audit_ingest,audit_worker;
ALTER FUNCTION audit_lab.apply_batch(text,integer,jsonb) SECURITY DEFINER SET search_path TO audit_lab,pg_catalog,pg_temp;
ALTER FUNCTION audit_lab.claim_alert(text,timestamptz) SECURITY DEFINER SET search_path TO audit_lab,pg_catalog,pg_temp;
ALTER FUNCTION audit_lab.fixture_send(text,text,integer,timestamptz) SECURITY DEFINER SET search_path TO audit_lab,pg_catalog,pg_temp;
ALTER FUNCTION audit_lab.complete_alert(text,text,integer,timestamptz,text,text) SECURITY DEFINER SET search_path TO audit_lab,pg_catalog,pg_temp;
GRANT EXECUTE ON FUNCTION audit_lab.apply_batch(text,integer,jsonb) TO audit_ingest;
GRANT EXECUTE ON FUNCTION audit_lab.claim_alert(text,timestamptz),audit_lab.fixture_send(text,text,integer,timestamptz),audit_lab.complete_alert(text,text,integer,timestamptz,text,text) TO audit_worker;
