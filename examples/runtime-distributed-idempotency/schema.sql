-- Apply after runtime-distributed-rate/schema.sql in an isolated database.
BEGIN;
CREATE TABLE rate_lab.receipt (
 source text NOT NULL CHECK(source IN ('crm','seo','support')),
 event_id text NOT NULL CHECK(event_id ~ '^[a-z][a-z0-9-]{0,63}$'),
 digest text NOT NULL CHECK(digest ~ '^[0-9a-f]{64}$'),
 received_at bigint NOT NULL,
 PRIMARY KEY(source,event_id)
);
CREATE FUNCTION rate_lab.receive(p_source text,p_event text,p_digest text) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, rate_lab
SET lock_timeout = '500ms'
AS $$
DECLARE delay integer; existing text; stamp bigint;
BEGIN
 IF p_source IS NULL OR p_source NOT IN ('crm','seo','support') OR
    p_event IS NULL OR p_event !~ '^[a-z][a-z0-9-]{0,63}$' OR
    p_digest IS NULL OR p_digest !~ '^[0-9a-f]{64}$'
 THEN RAISE EXCEPTION 'invalid receipt metadata'; END IF;
 -- The existing admission function locks the global policy row until this
 -- transaction commits. Both quota and receipt changes commit or roll back together.
 delay := rate_lab.admit(p_source);
 IF delay>0 THEN RETURN 'throttle:'||delay; END IF;
 SELECT digest INTO existing FROM rate_lab.receipt WHERE source=p_source AND event_id=p_event;
 IF FOUND THEN
   IF existing=p_digest THEN RETURN 'duplicate'; ELSE RETURN 'conflict'; END IF;
 END IF;
 IF (SELECT count(*) FROM rate_lab.receipt)>=8 THEN RETURN 'capacity'; END IF;
 SELECT last_seen INTO STRICT stamp FROM rate_lab.policy WHERE id=1;
 INSERT INTO rate_lab.receipt VALUES(p_source,p_event,p_digest,stamp);
 RETURN 'accepted';
END $$;
REVOKE ALL ON rate_lab.receipt FROM PUBLIC,fixture_rate;
REVOKE ALL ON FUNCTION rate_lab.receive(text,text,text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION rate_lab.admit(text) FROM fixture_rate;
GRANT EXECUTE ON FUNCTION rate_lab.receive(text,text,text) TO fixture_rate;
COMMIT;
