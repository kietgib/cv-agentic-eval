-- Vết chạy của trợ lý: để xem lại công cụ đã gọi, lỗi, token và thời gian
CREATE TABLE IF NOT EXISTS agent_runs (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username          TEXT NOT NULL,
    question          TEXT NOT NULL,
    answer            TEXT NOT NULL,
    status            TEXT NOT NULL CHECK (status IN ('completed', 'step_limit', 'error')),
    model_id          TEXT NOT NULL,
    steps             JSONB NOT NULL DEFAULT '[]'::jsonb,
    warnings          JSONB NOT NULL DEFAULT '[]'::jsonb,
    llm_calls         INTEGER NOT NULL DEFAULT 0,
    prompt_tokens     INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    duration_ms       INTEGER NOT NULL DEFAULT 0,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_agent_runs_created ON agent_runs (created_at DESC);
