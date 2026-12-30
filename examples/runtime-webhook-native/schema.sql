CREATE SCHEMA webhook_lab;
CREATE TABLE webhook_lab.receipt(source text NOT NULL CHECK(source IN ('crm','seo','support')),event_id text NOT NULL CHECK(event_id ~ '^[a-z][a-z0-9-]{0,63}$'),body_sha256 text NOT NULL CHECK(body_sha256 ~ '^[0-9a-f]{64}$'),PRIMARY KEY(source,event_id));
CREATE FUNCTION webhook_lab.receive(p_source text,p_event text,p_digest text) RETURNS jsonb
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,webhook_lab AS $$
DECLARE existing text; outcome text;
BEGIN
  IF p_source IS NULL OR p_source NOT IN ('crm','seo','support') OR p_event IS NULL OR p_event !~ '^[a-z][a-z0-9-]{0,63}$' OR p_digest IS NULL OR p_digest !~ '^[0-9a-f]{64}$' THEN RAISE EXCEPTION 'invalid fixture receipt'; END IF;
  INSERT INTO webhook_lab.receipt VALUES(p_source,p_event,p_digest) ON CONFLICT DO NOTHING;
  IF FOUND THEN outcome:='inserted';
  ELSE SELECT body_sha256 INTO STRICT existing FROM webhook_lab.receipt WHERE source=p_source AND event_id=p_event;
    outcome:=CASE WHEN existing=p_digest THEN 'duplicate' ELSE 'conflict' END;
  END IF;
  RETURN jsonb_build_object('status',outcome,'source',p_source,'eventId',p_event,'bodySha256',p_digest);
END; $$;
REVOKE ALL ON SCHEMA webhook_lab FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA webhook_lab FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA webhook_lab FROM PUBLIC;
GRANT USAGE ON SCHEMA webhook_lab TO fixture_webhook;
GRANT EXECUTE ON FUNCTION webhook_lab.receive(text,text,text) TO fixture_webhook;
