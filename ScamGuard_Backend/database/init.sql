-- Schema mới cho bản Backend tích hợp. Không thay đổi bảng scan_history tuần 1.
CREATE TABLE IF NOT EXISTS clients (
    id UUID PRIMARY KEY,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS scan_records (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id UUID NOT NULL REFERENCES clients(id),
    request_id UUID NOT NULL,
    request_hash TEXT NOT NULL,
    scan_type TEXT NOT NULL CHECK (scan_type IN ('sms', 'url')),
    content TEXT NOT NULL CHECK (char_length(content) BETWEEN 1 AND 10000),
    sender TEXT CHECK (char_length(sender) <= 100),
    analysis_status TEXT NOT NULL CHECK (analysis_status IN ('pending', 'completed')),
    risk_level TEXT CHECK (risk_level IN ('low', 'medium', 'high')),
    risk_score SMALLINT CHECK (risk_score BETWEEN 0 AND 100),
    reasons JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(reasons) = 'array'),
    engine TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_scan_request UNIQUE (owner_id, request_id),
    CONSTRAINT ck_analysis_fields CHECK (
        (analysis_status = 'pending' AND risk_level IS NULL AND risk_score IS NULL)
        OR
        (analysis_status = 'completed' AND risk_level IS NOT NULL AND risk_score IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_scan_records_owner_id
    ON scan_records (owner_id, id DESC);
