CREATE TABLE call_records (
    id              BIGSERIAL       PRIMARY KEY,
    customer_phone  VARCHAR(20)     NOT NULL,
    channel         VARCHAR(10)     NOT NULL CHECK (channel IN ('voice', 'whatsapp', 'chat')),
    transcript      TEXT            NOT NULL,
    ai_response     TEXT            NOT NULL,
    intent          VARCHAR(100),
    outcome         VARCHAR(10)     NOT NULL CHECK (outcome IN ('resolved', 'escalated', 'failed')),
    confidence      NUMERIC(4, 3)   NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    csat_score      SMALLINT        CHECK (csat_score >= 1 AND csat_score <= 5),  -- nullable; collected post-call
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    duration_secs   INTEGER         NOT NULL CHECK (duration_secs >= 0)
);

-- Covers lookups by phone number, ordered by most recent first.
-- Used by get_recent() and any "show me this customer's history" query.
CREATE INDEX idx_call_records_phone_created
    ON call_records (customer_phone, created_at DESC);

-- Speeds up the analytics query that groups by intent and filters on outcome/time.
-- Without this, the low-resolution-rate query would full-scan the table.
CREATE INDEX idx_call_records_intent_outcome
    ON call_records (intent, outcome, created_at DESC);

-- Enables efficient filtering by channel + time range for dashboards
-- (e.g., "show me all WhatsApp interactions this week").
CREATE INDEX idx_call_records_channel_created
    ON call_records (channel, created_at DESC);
