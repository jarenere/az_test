output "lambda_function_name" {
  description = "The name of the Lambda function."
  value       = aws_lambda_function.license_sync.function_name
}

output "lambda_function_arn" {
  description = "The ARN of the Lambda function."
  value       = aws_lambda_function.license_sync.arn
}

output "iam_role_name" {
  description = "The name of the IAM role for the Lambda function."
  value       = aws_iam_role.lambda_exec_role.name
}

output "cloudwatch_event_rule_name" {
  description = "The name of the CloudWatch event rule."
  value       = aws_cloudwatch_event_rule.schedule.name
}