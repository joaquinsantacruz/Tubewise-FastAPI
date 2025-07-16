import boto3
import os
import json

def send_sns_alert(message: str):
    sns_client = boto3.client(
        "sns",
        region_name=os.getenv("AWS_REGION", "us-east-2"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
    )

    topic_arn = os.getenv("TOPIC_ARN")

    response = sns_client.publish(
        TopicArn=topic_arn,
        Message=json.dumps({"text": message})
    )

    return response
