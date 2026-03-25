output "dashboard_url" {
  description = "Live uptime dashboard URL — open in browser"
  value       = aws_lambda_function_url.dashboard_url.function_url
}

output "monitor_lambda" {
  value = aws_lambda_function.monitor.function_name
}

output "s3_config_bucket" {
  value = "s3://${aws_s3_bucket.monitor_config.id}/${var.s3_key}"
}

output "sns_topic_arn" {
  value = aws_sns_topic.alerts.arn
}
