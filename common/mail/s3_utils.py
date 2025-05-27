from dotenv import load_dotenv
import os
import boto3

load_dotenv()

def get_template_from_s3(bucket: str, key: str) -> str:
    """
    Retrieves a text-based file (such as an HTML template) from an S3 bucket.

    Args:
        bucket (str): The name of the S3 bucket where the file is stored.
        key (str): The full path (object key) to the file in the S3 bucket.

    Returns:
        str: The decoded content of the file as a UTF-8 string.

    Raises:
        botocore.exceptions.NoCredentialsError: If AWS credentials are not found.
        botocore.exceptions.ClientError: If the object does not exist or access is denied.
    """
    s3 = boto3.client(
        "s3",
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
    )
    obj = s3.get_object(Bucket=bucket, Key=key)
    return obj["Body"].read().decode("utf-8")
