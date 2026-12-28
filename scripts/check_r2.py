"""Kiểm tra đọc/ghi R2. Dùng: uv run python -m scripts.check_r2"""

import os

import boto3
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv()

account_id = os.environ["R2_ACCOUNT_ID"]
bucket = os.environ["R2_BUCKET_NAME"]

s3 = boto3.client(
    service_name="s3",
    endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
    aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
    region_name="auto",
    config=Config(signature_version="s3v4"),
)

test_key = "_healthcheck/ping.txt"

s3.put_object(Bucket=bucket, Key=test_key, Body=b"r2 ok", ContentType="text/plain")
body = s3.get_object(Bucket=bucket, Key=test_key)["Body"].read().decode("utf-8")
print("Read back:", body)

# Cách trả file CV gốc cho HR xem an toàn mà không phải mở public bucket
url = s3.generate_presigned_url(
    "get_object",
    Params={"Bucket": bucket, "Key": test_key},
    ExpiresIn=300,
)
print("Presigned URL (5 phút):", url)

s3.delete_object(Bucket=bucket, Key=test_key)
print("R2 OK & đã xóa file test.")
