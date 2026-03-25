import boto3
from botocore.exceptions import ClientError
from datetime import datetime, timezone
from boto3.dynamodb.conditions import Key
from config import AWS_REGION, MONITOR_TABLE, HISTORY_TABLE
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import DynamoDBServiceResource

dynamodb: "DynamoDBServiceResource" = boto3.resource("dynamodb", region_name=AWS_REGION)  # type: ignore
status_table = dynamodb.Table(MONITOR_TABLE)
history_table = dynamodb.Table(HISTORY_TABLE)


def get_previous_status(url: str) -> str | None:
    try:
        resp = status_table.get_item(Key={"website_url": url})
        item = resp.get("Item")
        return str(item.get("status")) if item else None
    except ClientError as e:
        print(f"[DynamoDB] get_item error: {e}")
        return None


def save_current_status(result: dict):
    try:
        status_table.put_item(Item={
            "website_url":      result["website_url"],
            "name":             result["name"],
            "status":           result["status"],
            "status_code":      result["status_code"],
            "response_time_ms": result["response_time"],
            "last_checked":     result["checked_at"],
            "error":            result["error"] or "None",
            "updated_at":       datetime.now(timezone.utc).isoformat(),
        })
    except ClientError as e:
        print(f"[DynamoDB] put_item (status) error: {e}")


def save_history(result: dict):
    try:
        history_table.put_item(Item={
            "website_url":      result["website_url"],
            "checked_at":       result["checked_at"],
            "name":             result["name"],
            "status":           result["status"],
            "status_code":      result["status_code"],
            "response_time_ms": result["response_time"],
            "error":            result["error"] or "None",
        })
    except ClientError as e:
        print(f"[DynamoDB] put_item (history) error: {e}")
