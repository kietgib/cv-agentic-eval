-- Tài khoản HR, mã mời, tin tuyển dụng công khai và đơn ứng tuyển
CREATE TABLE IF NOT EXISTS users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'hr' CHECK (role IN ('admin', 'hr')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS invites (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code_hash   CHAR(64) NOT NULL UNIQUE,
    created_by  TEXT NOT NULL,
    expires_at  TIMESTAMPTZ NOT NULL,
    used_at     TIMESTAMPTZ,
    used_by     TEXT
);

ALTER TABLE job_descriptions ADD COLUMN IF NOT EXISTS description TEXT NOT NULL DEFAULT '';
ALTER TABLE job_descriptions ADD COLUMN IF NOT EXISTS benefits TEXT NOT NULL DEFAULT '';
ALTER TABLE job_descriptions ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'draft'
    CHECK (status IN ('draft', 'open', 'closed'));

-- Thông tin liên hệ chỉ nằm ở bảng này; trợ lý và LLM không đọc
CREATE TABLE IF NOT EXISTS applications (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    jd_id      UUID NOT NULL REFERENCES job_descriptions(id) ON DELETE CASCADE,
    cv_id      UUID NOT NULL REFERENCES candidates_cv(id) ON DELETE CASCADE,
    full_name  TEXT NOT NULL,
    email      TEXT NOT NULL,
    phone      TEXT NOT NULL DEFAULT '',
    status     TEXT NOT NULL DEFAULT 'new'
               CHECK (status IN ('new', 'screening', 'interview', 'rejected', 'hired')),
    consent_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (jd_id, cv_id)
);
