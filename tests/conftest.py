"""Đặt biến môi trường giả TRƯỚC khi import app, để test không bao giờ chạm dịch vụ thật."""

import os

os.environ.update(
    DATABASE_URL=os.environ.get("TEST_DATABASE_URL", "postgresql://test:test@localhost/test"),
    R2_ACCOUNT_ID="test",
    R2_ACCESS_KEY_ID="test",
    R2_SECRET_ACCESS_KEY="test",
    R2_BUCKET_NAME="test",
    JWT_SECRET="test-secret-" * 4,
    HR_DEMO_USERNAME="hr",
    HR_DEMO_PASSWORD="pw",
    LLM_BASE_URL="http://llm.invalid/v1",
    LLM_API_KEY="test",
    LLM_MODEL="test",
    APP_ENV="dev",
    EMBEDDING_BASE_URL="http://embed.invalid/v1",
    EMBEDDING_API_KEY="test",
    EMBEDDING_MODEL="test-embed",
    EMBEDDING_DIM="768",
)
