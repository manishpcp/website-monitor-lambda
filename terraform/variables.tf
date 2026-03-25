variable "aws_region" {
  description = "AWS region to deploy resources"
  default     = "us-east-1"
}

variable "alert_email" {
  description = "Email address to receive uptime alerts via SNS"
  type        = string
}

variable "check_interval_minutes" {
  description = "How often to run the monitor in minutes"
  default     = 15
}

variable "lambda_timeout" {
  description = "Monitor Lambda timeout in seconds"
  default     = 300
}

variable "lambda_memory" {
  description = "Lambda memory in MB"
  default     = 256
}

variable "website_source" {
  description = "Source to load website list: 's3' or 'dynamodb'"
  default     = "s3"
}

variable "s3_key" {
  description = "S3 object key path for the websites CSV"
  default     = "config/websites.csv"
}

variable "log_retention_days" {
  description = "CloudWatch log retention in days"
  default     = 14
}

variable "history_ttl_days" {
  description = "Days to retain history records in DynamoDB"
  default     = 90
}
