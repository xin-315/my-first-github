CREATE EXTENSION IF NOT EXISTS vector;

CREATE TYPE point_type AS ENUM ('定义', '公式', '流程', '对比', '例子', '易错');

CREATE TABLE documents (
    id uuid PRIMARY KEY,
    file_hash char(64) NOT NULL,
    text_fingerprint char(64),
    title text NOT NULL,
    course text NOT NULL DEFAULT '',
    pipeline_ver char(64) NOT NULL,
    status text NOT NULL CHECK (status IN ('parsed', 'extracting', 'partial', 'ready', 'failed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (file_hash, pipeline_ver)
);
CREATE UNIQUE INDEX documents_text_pipeline ON documents (text_fingerprint, pipeline_ver);

CREATE TABLE slides (
    doc_id uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    idx integer NOT NULL CHECK (idx > 0),
    title text NOT NULL,
    body_text text NOT NULL,
    notes text NOT NULL,
    image_keys jsonb NOT NULL DEFAULT '[]',
    vision_caption text,
    topic text,
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'ready', 'skipped', 'failed')),
    error_code text,
    PRIMARY KEY (doc_id, idx)
);

CREATE TABLE clusters (
    id uuid PRIMARY KEY,
    doc_id uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    name text NOT NULL,
    parent_id uuid,
    order_idx integer NOT NULL CHECK (order_idx >= 0),
    UNIQUE (doc_id, id),
    UNIQUE (doc_id, order_idx),
    FOREIGN KEY (doc_id, parent_id) REFERENCES clusters(doc_id, id)
);

CREATE TABLE points (
    id uuid PRIMARY KEY,
    doc_id uuid NOT NULL,
    slide_idx integer NOT NULL,
    type point_type NOT NULL,
    text text NOT NULL CHECK (length(btrim(text)) > 0),
    terms text[] NOT NULL,
    importance smallint NOT NULL CHECK (importance BETWEEN 1 AND 3),
    cluster_id uuid,
    embedding vector(1536),
    point_hash char(64) NOT NULL,
    UNIQUE (doc_id, slide_idx, point_hash),
    FOREIGN KEY (doc_id, slide_idx) REFERENCES slides(doc_id, idx) ON DELETE CASCADE,
    FOREIGN KEY (doc_id, cluster_id) REFERENCES clusters(doc_id, id)
);

CREATE TABLE notes (
    id uuid PRIMARY KEY,
    doc_id uuid NOT NULL,
    cluster_id uuid NOT NULL,
    content text NOT NULL CHECK (length(btrim(content)) > 0),
    model_ver text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (doc_id, cluster_id, model_ver),
    FOREIGN KEY (doc_id, cluster_id) REFERENCES clusters(doc_id, id) ON DELETE CASCADE
);

CREATE TABLE jobs (
    id uuid PRIMARY KEY,
    file_hash char(64) NOT NULL,
    pipeline_ver char(64) NOT NULL,
    doc_id uuid REFERENCES documents(id),
    delivery_id uuid,
    title text NOT NULL,
    course text NOT NULL,
    stage text NOT NULL CHECK (stage IN ('parse', 'dedup', 'extract')),
    status text NOT NULL CHECK (status IN ('queued', 'running', 'ready', 'partial', 'failed', 'deduplicated')),
    completed_pages integer NOT NULL DEFAULT 0 CHECK (completed_pages >= 0),
    total_pages integer NOT NULL DEFAULT 0 CHECK (total_pages >= completed_pages),
    failed_pages integer NOT NULL DEFAULT 0 CHECK (failed_pages BETWEEN 0 AND completed_pages),
    error_code text,
    metrics jsonb NOT NULL DEFAULT '{}',
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (file_hash, pipeline_ver)
);
CREATE INDEX jobs_document ON jobs (doc_id);

CREATE TABLE extraction_cache (
    chunk_hash char(64) PRIMARY KEY,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
