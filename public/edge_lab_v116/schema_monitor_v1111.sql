-- GarminAI Public v1.1.11: EXISTING Cloudflare D1 only, additive fictional lab.
-- DO NOT run in Neon; no Garmin push/activity payload may be stored here.
-- Fixed per-pseudonym synthetic receipt and a bounded code-only journal.
CREATE TABLE IF NOT EXISTS lab_monitor_v1111 (
    recipient_key TEXT NOT NULL CHECK(length(recipient_key)=64 AND recipient_key NOT GLOB '*[^0-9a-f]*'),
    event_id TEXT NOT NULL CHECK(length(event_id)=56 AND event_id GLOB 'SYNTHETIC_MONITOR_V1111_*' AND substr(event_id,25) NOT GLOB '*[^0-9a-f]*'),
    payload_digest TEXT NOT NULL CHECK(length(payload_digest)=64 AND payload_digest NOT GLOB '*[^0-9a-f]*'),
    attempt_count INTEGER NOT NULL DEFAULT 0 CHECK(attempt_count BETWEEN 0 AND 4),
    last_failure_code TEXT NOT NULL DEFAULT 'NONE' CHECK(last_failure_code IN
        ('NONE','SIMULATED_NEON_UNAVAILABLE','SIMULATED_D1_ACK_UNAVAILABLE')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    acked_at TEXT DEFAULT NULL,
    PRIMARY KEY(recipient_key,event_id)
);

CREATE TABLE IF NOT EXISTS lab_monitor_history_v1111 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipient_key TEXT NOT NULL,
    event_id TEXT NOT NULL,
    attempt_no INTEGER NOT NULL CHECK(attempt_no BETWEEN 0 AND 4),
    action TEXT NOT NULL CHECK(action IN ('SEED','CLAIM','FAIL','ACK')),
    failure_code TEXT NOT NULL DEFAULT 'NONE' CHECK(failure_code IN
        ('NONE','SIMULATED_NEON_UNAVAILABLE','SIMULATED_D1_ACK_UNAVAILABLE')),
    at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(recipient_key,event_id,attempt_no,action),
    FOREIGN KEY(recipient_key,event_id) REFERENCES lab_monitor_v1111(recipient_key,event_id)
);
CREATE INDEX IF NOT EXISTS ix_lab_monitor_history_v1111_subject
    ON lab_monitor_history_v1111(recipient_key,event_id,id DESC);
