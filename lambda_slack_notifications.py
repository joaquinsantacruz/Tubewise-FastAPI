import json
import os
import urllib.request

SLACK_WEBHOOK_URL = os.environ["SLACK_WEBHOOK_URL"]

def lambda_handler(event, context):
    for record in event["Records"]:
        message = record["Sns"]["Message"]

        slack_payload = {
            "text": f"🚨 *Tubewise Alert*\n```{message}```"
        }

        req = urllib.request.Request(
            SLACK_WEBHOOK_URL,
            data=json.dumps(slack_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )

        try:
            urllib.request.urlopen(req)
        except Exception as e:
            print(f"Error sending to Slack: {e}")

    return {"status": "OK"}
