CREATE TABLE IF NOT EXISTS public.linkedin_publish_claim (
    queue_key text NOT NULL CHECK (btrim(queue_key) <> ''),
    source_id text NOT NULL CHECK (btrim(source_id) <> ''),
    execution_id text NOT NULL CHECK (btrim(execution_id) <> ''),
    acquired_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (queue_key, source_id)
);
