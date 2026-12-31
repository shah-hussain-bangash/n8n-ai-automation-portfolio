-- Disposable PostgreSQL coordinator. Install as fixture owner after creating fixture_rate.
BEGIN;
CREATE SCHEMA rate_lab;
REVOKE ALL ON SCHEMA rate_lab FROM PUBLIC;
CREATE TABLE rate_lab.policy (
 id integer PRIMARY KEY CHECK(id=1),
 last_seen bigint NOT NULL DEFAULT -1,
 fixture_clock bigint CHECK(fixture_clock BETWEEN 1000000000 AND 9999999999)
);
INSERT INTO rate_lab.policy(id,fixture_clock) VALUES(1,1798632000);
CREATE TABLE rate_lab.admission (
 source text NOT NULL CHECK(source IN ('crm','seo','support')),
 admitted_at bigint NOT NULL
);
CREATE FUNCTION rate_lab.admit(p_source text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, rate_lab
SET lock_timeout = '500ms'
AS $$
DECLARE state rate_lab.policy%ROWTYPE; t bigint; own_count integer; total_count integer;
 own_oldest bigint; total_oldest bigint; delay integer := 0;
BEGIN
 IF p_source IS NULL OR p_source NOT IN ('crm','seo','support') THEN RAISE EXCEPTION 'invalid scope'; END IF;
 -- One lock serializes both scopes across all independent database sessions.
 SELECT * INTO STRICT state FROM rate_lab.policy WHERE id=1 FOR UPDATE;
 t := COALESCE(state.fixture_clock, floor(extract(epoch FROM clock_timestamp()))::bigint);
 IF t < state.last_seen THEN RAISE EXCEPTION 'clock moved backward'; END IF;
 UPDATE rate_lab.policy SET last_seen=t WHERE id=1;
 DELETE FROM rate_lab.admission WHERE admitted_at <= t-10;
 IF EXISTS(SELECT 1 FROM rate_lab.admission WHERE admitted_at>t)
   OR EXISTS(SELECT 1 FROM rate_lab.admission GROUP BY source HAVING count(*)>3)
 THEN RAISE EXCEPTION 'invalid admission state'; END IF;
 SELECT count(*),min(admitted_at) INTO total_count,total_oldest FROM rate_lab.admission;
 SELECT count(*),min(admitted_at) INTO own_count,own_oldest FROM rate_lab.admission WHERE source=p_source;
 IF total_count>6 THEN RAISE EXCEPTION 'invalid global state'; END IF;
 IF own_count=3 THEN delay := greatest(delay,(own_oldest+10-t)::integer); END IF;
 IF total_count=6 THEN delay := greatest(delay,(total_oldest+10-t)::integer); END IF;
 IF delay>0 THEN RETURN delay; END IF;
 INSERT INTO rate_lab.admission VALUES(p_source,t);
 RETURN 0;
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA rate_lab FROM PUBLIC,fixture_rate;
REVOKE ALL ON FUNCTION rate_lab.admit(text) FROM PUBLIC;
GRANT USAGE ON SCHEMA rate_lab TO fixture_rate;
GRANT EXECUTE ON FUNCTION rate_lab.admit(text) TO fixture_rate;
COMMIT;
