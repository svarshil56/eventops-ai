-- Run explicitly with a migration role in the application-state database.
-- Keep this database separate from the read-only festival data connection.
CREATE TABLE IF NOT EXISTS saarthi_state (
    scope text NOT NULL,
    key text NOT NULL,
    payload jsonb NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (scope, key)
);

CREATE INDEX IF NOT EXISTS saarthi_state_document_idx
    ON saarthi_state (scope, (payload->>'document_id'));

CREATE TABLE IF NOT EXISTS saarthi_upload_jobs (
    namespace text NOT NULL,
    job_id text NOT NULL,
    filename text NOT NULL,
    file_size_bytes bigint NOT NULL,
    content bytea,
    status text NOT NULL DEFAULT 'queued',
    chunks_created integer NOT NULL DEFAULT 0,
    error text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    lease_until timestamptz,
    PRIMARY KEY (namespace, job_id)
);
CREATE INDEX IF NOT EXISTS saarthi_upload_pending_idx
    ON saarthi_upload_jobs(namespace, status, created_at);
