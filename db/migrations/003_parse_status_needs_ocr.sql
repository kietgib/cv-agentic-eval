-- 'needs_ocr': PDF scan. 'needs_review': còn sót PII sau khi che.
ALTER TABLE candidates_cv DROP CONSTRAINT IF EXISTS candidates_cv_parse_status_check;
ALTER TABLE candidates_cv
    ADD CONSTRAINT candidates_cv_parse_status_check
    CHECK (parse_status IN ('pending', 'parsed', 'failed', 'needs_ocr', 'needs_review'));
