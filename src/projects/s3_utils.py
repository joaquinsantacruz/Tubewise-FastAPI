import os
import boto3
from uuid import uuid4
from fastapi import UploadFile


def get_s3_client():
    return boto3.client(
        "s3",
        aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
        region_name=os.environ["AWS_REGION"],
    )

def upload_to_s3(file: UploadFile, project_id: int) -> str:
    s3 = get_s3_client()
    bucket = os.environ["S3_BUCKET_NAME"]
    ext = file.filename.split(".")[-1]
    key = f"projects/{project_id}/{uuid4()}.{ext}"

    s3.upload_fileobj(
        file.file,
        bucket,
        key,
        ExtraArgs={"ContentType": file.content_type}
    )
    return key  # ← Retornamos solo la KEY, no la URL pública


def generate_presigned_url(key: str, expires_in: int = 900) -> str:
    s3 = get_s3_client()
    bucket = os.environ["S3_BUCKET_NAME"]

    url = s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket, "Key": key},
        ExpiresIn=expires_in
    )
    return url
