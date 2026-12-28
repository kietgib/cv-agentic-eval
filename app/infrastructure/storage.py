"""Object storage Cloudflare R2: nơi duy nhất biết bucket và S3 API."""

import boto3
from botocore.config import Config

from app.core.config import settings

r2_client = boto3.client(
    service_name="s3",
    endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
    aws_access_key_id=settings.r2_access_key_id,
    aws_secret_access_key=settings.r2_secret_access_key,
    region_name="auto",
    config=Config(signature_version="s3v4"),
)


def put_pdf(key: str, content: bytes) -> None:
    r2_client.put_object(
        Bucket=settings.r2_bucket_name,
        Key=key,
        Body=content,
        ContentType="application/pdf",
    )


def get_object_bytes(key: str) -> bytes:
    obj = r2_client.get_object(Bucket=settings.r2_bucket_name, Key=key)
    return obj["Body"].read()


def presigned_get_url(key: str, ttl_seconds: int) -> str:
    return r2_client.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.r2_bucket_name, "Key": key},
        ExpiresIn=ttl_seconds,
    )
