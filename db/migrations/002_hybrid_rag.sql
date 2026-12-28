ALTER TABLE candidates_cv
    ADD COLUMN IF NOT EXISTS embedding vector(768),
    ADD COLUMN IF NOT EXISTS embedding_model text,
    ADD COLUMN IF NOT EXISTS embedded_at timestamptz,
    ADD COLUMN IF NOT EXISTS search_text text NOT NULL DEFAULT '';

-- schema.sql đã tạo search_tsv từ masked_text nên phải bỏ rồi tạo lại.
-- Dùng từ điển 'simple' trên văn bản đã bỏ dấu tiếng Việt ở tầng Python.
ALTER TABLE candidates_cv DROP COLUMN IF EXISTS search_tsv;
ALTER TABLE candidates_cv
    ADD COLUMN search_tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple', search_text)) STORED;

CREATE INDEX IF NOT EXISTS idx_cv_tsv_gin ON candidates_cv USING gin (search_tsv);
