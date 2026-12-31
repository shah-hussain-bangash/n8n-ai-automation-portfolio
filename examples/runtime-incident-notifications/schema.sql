-- Fresh synthetic installation after runtime-observability; no live provider calls.
BEGIN;
CREATE TABLE rate_lab.notification (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 kind text NOT NULL REFERENCES rate_lab.incident(kind),
 generation integer NOT NULL CHECK(generation>0),
 event text NOT NULL CHECK(event IN ('opened','resolved','escalated')),
 created_at bigint NOT NULL, available_at bigint NOT NULL,
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','leased','delivered','dead')),
 attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
 token uuid UNIQUE, lease_until bigint, confirmed_at bigint,
 UNIQUE(kind,generation,event),
 CHECK((state='leased' AND token IS NOT NULL AND lease_until IS NOT NULL) OR (state<>'leased' AND token IS NULL AND lease_until IS NULL)),
 CHECK((state='delivered')=(confirmed_at IS NOT NULL))
);
CREATE TABLE rate_lab.notification_receipt (
 notice_id uuid PRIMARY KEY REFERENCES rate_lab.notification(id), received_at bigint NOT NULL
);
CREATE TABLE rate_lab.incident_ack (
 kind text NOT NULL REFERENCES rate_lab.incident(kind), generation integer NOT NULL,
 acknowledged_at bigint NOT NULL, PRIMARY KEY(kind,generation)
);
CREATE FUNCTION rate_lab.enqueue_notification() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,rate_lab AS $$
BEGIN
 INSERT INTO rate_lab.notification(kind,generation,event,created_at,available_at)
 VALUES(NEW.kind,NEW.generation,NEW.event,NEW.happened_at,NEW.happened_at);
 RETURN NEW;
END $$;
CREATE TRIGGER enqueue_notification AFTER INSERT ON rate_lab.alert_transition
 FOR EACH ROW EXECUTE FUNCTION rate_lab.enqueue_notification();
CREATE FUNCTION rate_lab.enqueue_escalations() RETURNS integer LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; n integer;
BEGIN
 t:=rate_lab.worker_now();
 INSERT INTO rate_lab.notification(kind,generation,event,created_at,available_at)
 SELECT i.kind,i.generation,'escalated',t,t FROM rate_lab.incident i
 WHERE i.active AND t-i.opened_at>=CASE WHEN i.kind='dead_letter' THEN 5 ELSE 10 END
 AND NOT EXISTS(SELECT 1 FROM rate_lab.incident_ack a WHERE a.kind=i.kind AND a.generation=i.generation)
 ON CONFLICT(kind,generation,event) DO NOTHING;
 GET DIAGNOSTICS n=ROW_COUNT; RETURN n;
END $$;
CREATE FUNCTION rate_lab.claim_notification() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; j rate_lab.notification%ROWTYPE;
BEGIN
 t:=rate_lab.worker_now();
 UPDATE rate_lab.notification SET state='dead',token=NULL,lease_until=NULL
 WHERE state='leased' AND lease_until<=t AND attempts=3;
 SELECT * INTO j FROM rate_lab.notification
 WHERE (state='pending' AND available_at<=t OR state='leased' AND lease_until<=t) AND attempts<3
 ORDER BY created_at,kind,generation,event LIMIT 1 FOR UPDATE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 UPDATE rate_lab.notification SET state='leased',attempts=attempts+1,token=gen_random_uuid(),lease_until=t+5
 WHERE id=j.id RETURNING * INTO j;
 RETURN jsonb_build_object('noticeId',j.id,'kind',j.kind,'generation',j.generation,'event',j.event,'attempt',j.attempts,'leaseToken',j.token);
END $$;
-- Simulated idempotent destination. Separate role; lookup strictly by current lease.
CREATE FUNCTION rate_lab.receive_notification(p_token uuid) RETURNS text LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; j rate_lab.notification%ROWTYPE; n integer;
BEGIN
 t:=rate_lab.worker_now();
 SELECT * INTO j FROM rate_lab.notification WHERE token=p_token AND state='leased' AND lease_until>t FOR UPDATE;
 IF NOT FOUND THEN RETURN 'stale'; END IF;
 INSERT INTO rate_lab.notification_receipt VALUES(j.id,t) ON CONFLICT DO NOTHING;
 GET DIAGNOSTICS n=ROW_COUNT;
 RETURN CASE WHEN n=1 THEN 'received' ELSE 'duplicate' END;
END $$;
CREATE FUNCTION rate_lab.finish_notification(p_token uuid,p_outcome text) RETURNS text LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; j rate_lab.notification%ROWTYPE; s text;
BEGIN
 IF p_outcome IS NULL OR p_outcome NOT IN ('success','transient','permanent') THEN RAISE EXCEPTION 'invalid notification outcome'; END IF;
 t:=rate_lab.worker_now();
 SELECT * INTO j FROM rate_lab.notification WHERE token=p_token AND state='leased' AND lease_until>t FOR UPDATE;
 IF NOT FOUND THEN RETURN 'stale'; END IF;
 IF p_outcome='success' THEN
  IF NOT EXISTS(SELECT 1 FROM rate_lab.notification_receipt WHERE notice_id=j.id) THEN RETURN 'unconfirmed'; END IF;
  s:='delivered';
 ELSIF p_outcome='permanent' OR j.attempts=3 THEN s:='dead';
 ELSE s:='pending'; END IF;
 UPDATE rate_lab.notification SET state=s,token=NULL,lease_until=NULL,
 available_at=CASE WHEN s='pending' THEN t+2*j.attempts ELSE available_at END,
 confirmed_at=CASE WHEN s='delivered' THEN t ELSE NULL END WHERE id=j.id;
 RETURN s;
END $$;
CREATE FUNCTION rate_lab.ack_incident(p_kind text,p_generation integer) RETURNS text LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,rate_lab SET lock_timeout='500ms' AS $$
DECLARE t bigint; i rate_lab.incident%ROWTYPE;
BEGIN
 IF p_kind IS NULL OR p_generation IS NULL OR p_generation<=0 THEN RAISE EXCEPTION 'invalid acknowledgement'; END IF;
 t:=rate_lab.worker_now();
 SELECT * INTO i FROM rate_lab.incident WHERE kind=p_kind FOR UPDATE;
 IF NOT FOUND OR i.generation<>p_generation OR NOT i.active THEN RETURN 'stale'; END IF;
 IF EXISTS(SELECT 1 FROM rate_lab.incident_ack a WHERE a.kind=p_kind AND a.generation=p_generation) THEN RETURN 'already_acknowledged'; END IF;
 IF NOT EXISTS(SELECT 1 FROM rate_lab.notification n WHERE n.kind=p_kind AND n.generation=p_generation AND n.event IN ('opened','escalated') AND n.state='delivered') THEN RETURN 'unconfirmed'; END IF;
 INSERT INTO rate_lab.incident_ack VALUES(p_kind,p_generation,t);
 RETURN 'acknowledged';
END $$;
CREATE VIEW rate_lab.notification_history AS
 SELECT n.kind,n.generation,n.event,n.created_at,n.state,n.attempts,n.confirmed_at,r.received_at
 FROM rate_lab.notification n LEFT JOIN rate_lab.notification_receipt r ON r.notice_id=n.id;
CREATE VIEW rate_lab.ack_history AS SELECT kind,generation,acknowledged_at FROM rate_lab.incident_ack;
REVOKE ALL ON rate_lab.notification,rate_lab.notification_receipt,rate_lab.incident_ack,rate_lab.notification_history,rate_lab.ack_history FROM PUBLIC;
REVOKE ALL ON FUNCTION rate_lab.enqueue_notification(),rate_lab.enqueue_escalations(),rate_lab.claim_notification(),rate_lab.receive_notification(uuid),rate_lab.finish_notification(uuid,text),rate_lab.ack_incident(text,integer) FROM PUBLIC;
GRANT USAGE ON SCHEMA rate_lab TO fixture_notifier,fixture_sink,fixture_responder;
GRANT EXECUTE ON FUNCTION rate_lab.enqueue_escalations() TO fixture_monitor;
GRANT EXECUTE ON FUNCTION rate_lab.claim_notification(),rate_lab.finish_notification(uuid,text) TO fixture_notifier;
GRANT EXECUTE ON FUNCTION rate_lab.receive_notification(uuid) TO fixture_sink;
GRANT EXECUTE ON FUNCTION rate_lab.ack_incident(text,integer) TO fixture_responder;
GRANT SELECT ON rate_lab.notification_history,rate_lab.ack_history TO fixture_reporter;
COMMIT;
