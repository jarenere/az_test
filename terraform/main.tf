provider "aws" {
  region = var.aws_region
}

locals {
  # Common tags to be applied to all resources
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}

# --- SSM Parameters ---
resource "aws_ssm_parameter" "tenant_id" {
  name  = "/${var.project_name}/${var.environment}/azure_tenant_id"
  type  = "SecureString"
  value = var.tenant_id
  tags  = local.common_tags
}

resource "aws_ssm_parameter" "client_id" {
  name  = "/${var.project_name}/${var.environment}/azure_client_id"
  type  = "SecureString"
  value = var.client_id
  tags  = local.common_tags
}

resource "aws_ssm_parameter" "client_secret" {
  name  = "/${var.project_name}/${var.environment}/azure_client_secret"
  type  = "SecureString"
  value = var.client_secret
  tags  = local.common_tags
}

resource "aws_ssm_parameter" "group_id" {
  name  = "/${var.project_name}/${var.environment}/azure_group_id"
  type  = "String"
  value = var.group_id
  tags  = local.common_tags
}

resource "aws_ssm_parameter" "extension_app_id" {
  name  = "/${var.project_name}/${var.environment}/azure_extension_app_id"
  type  = "String"
  value = var.extension_app_id
  tags  = local.common_tags
}

# --- IAM Role and Policy for Lambda ---
data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda_exec_role" {
  name               = "${var.project_name}-${var.environment}-lambda-exec-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
  tags               = local.common_tags
}

data "aws_iam_policy_document" "lambda_policy" {
  statement {
    actions = [
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents"
    ]
    resources = ["arn:aws:logs:*:*:*"]
  }

  statement {
    actions = ["ssm:GetParameter"]
    resources = [
      aws_ssm_parameter.tenant_id.arn,
      aws_ssm_parameter.client_id.arn,
      aws_ssm_parameter.client_secret.arn,
      aws_ssm_parameter.group_id.arn,
      aws_ssm_parameter.extension_app_id.arn
    ]
  }
}

resource "aws_iam_role_policy" "lambda_policy" {
  name   = "${var.project_name}-${var.environment}-lambda-policy"
  role   = aws_iam_role.lambda_exec_role.id
  policy = data.aws_iam_policy_document.lambda_policy.json
}

# --- Lambda Function ---
data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../src"
  output_path = "${path.module}/../dist/lambda.zip"
}

resource "aws_lambda_function" "license_sync" {
  function_name    = "${var.project_name}-${var.environment}"
  handler          = "main.lambda_handler"
  runtime          = "python3.9"
  role             = aws_iam_role.lambda_exec_role.arn
  timeout          = var.lambda_timeout
  memory_size      = var.lambda_memory_size
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256

  environment {
    variables = {
      TENANT_ID_SSM_PARAM        = aws_ssm_parameter.tenant_id.name
      CLIENT_ID_SSM_PARAM        = aws_ssm_parameter.client_id.name
      CLIENT_SECRET_SSM_PARAM    = aws_ssm_parameter.client_secret.name
      GROUP_ID_SSM_PARAM         = aws_ssm_parameter.group_id.name
      EXTENSION_APP_ID_SSM_PARAM = aws_ssm_parameter.extension_app_id.name
    }
  }

  tags = local.common_tags
}

# --- CloudWatch Event Rule ---
resource "aws_cloudwatch_event_rule" "schedule" {
  name                = "${var.project_name}-${var.environment}-schedule"
  description         = "Triggers the license sync Lambda function hourly."
  schedule_expression = var.lambda_schedule_expression
  tags                = local.common_tags
}

resource "aws_cloudwatch_event_target" "lambda" {
  rule      = aws_cloudwatch_event_rule.schedule.name
  target_id = "Lambda"
  arn       = aws_lambda_function.license_sync.arn
}

resource "aws_lambda_permission" "allow_cloudwatch" {
  statement_id  = "AllowExecutionFromCloudWatch"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.license_sync.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.schedule.arn
}