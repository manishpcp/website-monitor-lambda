import boto3
import json
from botocore.exceptions import ClientError
from config import AWS_REGION, SNS_TOPIC_ARN

sns = boto3.client("sns", region_name=AWS_REGION)


def send_alert(result: dict, previous_status: str | None):
    name       = result["name"]
    url        = result["website_url"]
    new_status = result["status"]
    emoji      = "🔴" if new_status == "DOWN" else "🟢"

    subject = f"{emoji} [{new_status}] {name} | Status Changed"[:100]

    body = f"""
Website Monitor Alert
{'='*52}
Website:        {name}
URL:            {url}
Status Change:  {previous_status or 'UNKNOWN'} → {new_status}
HTTP Status:    {result['status_code']}
Response Time:  {result['response_time']} ms
Checked At:     {result['checked_at']}
Error:          {result['error'] or 'None'}
{'='*52}
""".strip()

    try:
        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject,
            Message=body
        )
        print(f"[SNS] Alert sent for [{name}]: {previous_status} → {new_status}")
    except ClientError as e:
        print(f"[SNS] publish error: {e}")
