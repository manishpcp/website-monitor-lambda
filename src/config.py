import os

AWS_REGION      = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
MONITOR_TABLE   = os.environ.get("MONITOR_TABLE", "website_monitor_status")
HISTORY_TABLE   = os.environ.get("HISTORY_TABLE", "website_monitor_history")
SNS_TOPIC_ARN   = os.environ.get("SNS_TOPIC_ARN", "")
REQUEST_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "10"))
MAX_RETRIES     = int(os.environ.get("MAX_RETRIES", "3"))

# Website source — set ONE of these in Lambda env vars:
# WEBSITE_SOURCE = "s3"        → reads from S3 CSV
# WEBSITE_SOURCE = "dynamodb"  → reads from DynamoDB config table
WEBSITE_SOURCE      = os.environ.get("WEBSITE_SOURCE", "s3")

# S3 source config
S3_BUCKET           = os.environ.get("S3_BUCKET", "bucketforwebsites-851725607002-us-east-1-an")
S3_KEY              = os.environ.get("S3_KEY", "config/websites.csv")

# DynamoDB source config
WEBSITE_CONFIG_TABLE = os.environ.get("WEBSITE_CONFIG_TABLE", "website_config")
