CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE job_descriptions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    jd_code         TEXT NOT NULL UNIQUE,
    title           TEXT NOT NULL,
    location        TEXT NOT NULL,
    work_mode       TEXT NOT NULL CHECK (work_mode IN ('onsite', 'hybrid', 'remote')),
    min_years_exp   NUMERIC(4,1) NOT NULL DEFAULT 0,
    must_have_skills TEXT[] NOT NULL DEFAULT '{}',
    rubric_json     JSONB NOT NULL,
    -- Chỉnh số chiều (768/1024/1536) khớp đúng embedding model bạn chọn
    embedding       vector(768),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE candidates_cv (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sha256_hash      CHAR(64) NOT NULL UNIQUE,
    r2_object_key    TEXT NOT NULL,
    masked_text      TEXT NOT NULL,
    parsed_json      JSONB NOT NULL,
    years_experience NUMERIC(4,1) NOT NULL DEFAULT 0,
    location         TEXT,
    education_level  TEXT,
    skills           TEXT[] NOT NULL DEFAULT '{}',
    search_tsv       TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('simple', coalesce(masked_text, ''))
    ) STORED,
    embedding        vector(768),
    parse_status     TEXT NOT NULL DEFAULT 'parsed'
                     CHECK (parse_status IN ('pending', 'parsed', 'failed')),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Index phục vụ lọc cứng, BM25/full-text và dense vector search
CREATE INDEX idx_cv_skills_gin ON candidates_cv USING GIN (skills);
CREATE INDEX idx_cv_tsv_gin ON candidates_cv USING GIN (search_tsv);
CREATE INDEX idx_cv_location_exp ON candidates_cv (location, years_experience);
CREATE INDEX idx_cv_embedding_hnsw
    ON candidates_cv USING hnsw (embedding vector_cosine_ops);

CREATE TABLE cv_scores (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    jd_id               UUID NOT NULL REFERENCES job_descriptions(id) ON DELETE CASCADE,
    cv_id               UUID NOT NULL REFERENCES candidates_cv(id) ON DELETE CASCADE,
    prompt_version      TEXT NOT NULL,
    model_id            TEXT NOT NULL,
    hard_filter_passed  BOOLEAN NOT NULL,
    total_score         NUMERIC(5,2) NOT NULL CHECK (total_score BETWEEN 0 AND 100),
    band                TEXT NOT NULL
                        CHECK (band IN ('shortlist', 'borderline', 'below_threshold')),
    criterion_scores_json JSONB NOT NULL,
    gaps_json           JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (jd_id, cv_id, prompt_version, model_id)
);

CREATE INDEX idx_scores_jd_rank ON cv_scores (jd_id, total_score DESC);
