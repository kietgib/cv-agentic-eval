CREATE TABLE IF NOT EXISTS feedback (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    jd_id       UUID NOT NULL REFERENCES job_descriptions(id) ON DELETE CASCADE,
    cv_id       UUID NOT NULL REFERENCES candidates_cv(id) ON DELETE CASCADE,
    verdict     TEXT NOT NULL CHECK (verdict IN ('bad_match', 'good_match')),
    note        TEXT NOT NULL DEFAULT '',
    exported_at TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
