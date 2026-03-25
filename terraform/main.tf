terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

data "aws_caller_identity" "current" {}

locals {
  schedule_unit = var.check_interval_minutes == 1 ? "minute" : "minutes"
  bucket_name   = "website-monitor-config-${data.aws_caller_identity.current.account_id}"
}

# ─── S3 Bucket ────────────────────────────────────────────────────────────────
resource "aws_s3_bucket" "monitor_config" {
  bucket        = local.bucket_name
  force_destroy = true
  tags          = { Name = "website-monitor-config" }
}

resource "aws_s3_bucket_versioning" "monitor_config" {
  bucket = aws_s3_bucket.monitor_config.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_public_access_block" "monitor_config" {
  bucket                  = aws_s3_bucket.monitor_config.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# ─── S3 CSV Upload — stable pattern using source_hash ─────────────────────────
# Terraform uploads the file and only re-uploads when content changes [web:53]
resource "aws_s3_object" "websites_csv" {
  bucket       = aws_s3_bucket.monitor_config.id
  key          = var.s3_key
  source       = "${path.module}/../websites.csv"
  content_type = "text/csv"
  source_hash  = filemd5("${path.module}/../websites.csv")   # re-upload on content change

  depends_on = [aws_s3_bucket.monitor_config]
}

# ─── DynamoDB Tables ──────────────────────────────────────────────────────────
resource "aws_dynamodb_table" "status" {
  name         = "website_monitor_status"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "website_url"
  attribute {
    name = "website_url"
    type = "S"
  }
  tags = { Name = "website-monitor-status" }
}

resource "aws_dynamodb_table" "history" {
  name         = "website_monitor_history"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "website_url"
  range_key    = "checked_at"
  attribute {
    name = "website_url"
    type = "S"
  }
  attribute {
    name = "checked_at"
    type = "S"
  }
  ttl {
    attribute_name = "ttl"
    enabled        = true
  }
  tags = { Name = "website-monitor-history" }
}

resource "aws_dynamodb_table" "website_config" {
  name         = "website_config"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "website_url"
  attribute {
    name = "website_url"
    type = "S"
  }
  tags = { Name = "website-config" }
}

# ─── SNS ──────────────────────────────────────────────────────────────────────
resource "aws_sns_topic" "alerts" {
  name = "website-uptime-alerts"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# ─── IAM Role ─────────────────────────────────────────────────────────────────
resource "aws_iam_role" "lambda_role" {
  name = "website-monitor-lambda-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "website-monitor-policy"
  role = aws_iam_role.lambda_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "DynamoDBReadWrite"
        Effect = "Allow"
        Action = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:Query"]
        Resource = [aws_dynamodb_table.status.arn, aws_dynamodb_table.history.arn]
      },
      {
        Sid      = "DynamoDBConfigScan"
        Effect   = "Allow"
        Action   = ["dynamodb:Scan", "dynamodb:GetItem"]
        Resource = [aws_dynamodb_table.website_config.arn]
      },
      {
        Sid      = "DynamoDBStatusScan"
        Effect   = "Allow"
        Action   = ["dynamodb:Scan"]
        Resource = [aws_dynamodb_table.status.arn]
      },
      {
        Sid      = "S3ListBucket"
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = ["arn:aws:s3:::${local.bucket_name}"]
      },
      {
        Sid      = "S3GetObject"
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = ["arn:aws:s3:::${local.bucket_name}/*"]
      },
      {
        Sid      = "SNSPublish"
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = [aws_sns_topic.alerts.arn]
      },
      {
        Sid    = "CloudWatchLogs"
        Effect = "Allow"
        Action = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

# ─── Monitor Lambda ───────────────────────────────────────────────────────────
resource "aws_lambda_function" "monitor" {
  function_name    = "website-uptime-monitor"
  role             = aws_iam_role.lambda_role.arn
  handler          = "lambda_function.handler"
  runtime          = "python3.12"
  timeout          = 300
  memory_size      = var.lambda_memory
  filename         = "${path.module}/../website_monitor.zip"
  source_code_hash = filebase64sha256("${path.module}/../website_monitor.zip")

  environment {
    variables = {
      MONITOR_TABLE        = aws_dynamodb_table.status.name
      HISTORY_TABLE        = aws_dynamodb_table.history.name
      SNS_TOPIC_ARN        = aws_sns_topic.alerts.arn
      WEBSITE_SOURCE       = var.website_source
      S3_BUCKET            = aws_s3_bucket.monitor_config.id
      S3_KEY               = var.s3_key
      WEBSITE_CONFIG_TABLE = aws_dynamodb_table.website_config.name
      MAX_RETRIES          = "1"
      REQUEST_TIMEOUT      = "10"
      BATCH_SIZE           = "5"
      BATCH_DELAY          = "10"
      MAX_WORKERS          = "2"
    }
  }
  tags = { Name = "website-uptime-monitor" }
}

# ─── Dashboard Lambda ─────────────────────────────────────────────────────────
resource "aws_lambda_function" "dashboard" {
  function_name    = "website-uptime-dashboard"
  role             = aws_iam_role.lambda_role.arn
  handler          = "dashboard_function.handler"
  runtime          = "python3.12"
  timeout          = 30
  memory_size      = 128
  filename         = "${path.module}/../dashboard.zip"
  source_code_hash = filebase64sha256("${path.module}/../dashboard.zip")

  environment {
    variables = {
      MONITOR_TABLE = aws_dynamodb_table.status.name
    }
  }
  tags = { Name = "website-uptime-dashboard" }
}

# ─── Lambda Function URL (public dashboard URL) ───────────────────────────────
resource "aws_lambda_function_url" "dashboard_url" {
  function_name      = aws_lambda_function.dashboard.function_name
  authorization_type = "NONE"   # Public URL — no auth required to view dashboard
}

# ─── CloudWatch Log Groups ────────────────────────────────────────────────────
resource "aws_cloudwatch_log_group" "monitor_logs" {
  name              = "/aws/lambda/${aws_lambda_function.monitor.function_name}"
  retention_in_days = var.log_retention_days
}

resource "aws_cloudwatch_log_group" "dashboard_logs" {
  name              = "/aws/lambda/${aws_lambda_function.dashboard.function_name}"
  retention_in_days = var.log_retention_days
}

# ─── EventBridge Schedule ─────────────────────────────────────────────────────
resource "aws_cloudwatch_event_rule" "schedule" {
  name                = "website-monitor-schedule"
  description         = "Triggers website monitor every ${var.check_interval_minutes} ${local.schedule_unit}"
  schedule_expression = "rate(${var.check_interval_minutes} ${local.schedule_unit})"
}

resource "aws_cloudwatch_event_target" "lambda_target" {
  rule      = aws_cloudwatch_event_rule.schedule.name
  target_id = "website-monitor-lambda"
  arn       = aws_lambda_function.monitor.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.monitor.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.schedule.arn
}

# Permission 1 — InvokeFunctionUrl (for Function URL access)
resource "aws_lambda_permission" "dashboard_url_invoke_url" {
  statement_id           = "AllowPublicInvokeURL"
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = aws_lambda_function.dashboard.function_name
  principal              = "*"
  function_url_auth_type = "NONE"
}

# Permission 2 — InvokeFunction (required since Oct 2025)
resource "aws_lambda_permission" "dashboard_url_invoke" {
  statement_id  = "AllowPublicInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.dashboard.function_name
  principal     = "*"
}

