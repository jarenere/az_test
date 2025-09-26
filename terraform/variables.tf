variable "aws_region" {
  description = "The AWS region to deploy the resources."
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "The environment name (e.g., staging, production)."
  type        = string
}

variable "project_name" {
  description = "The name of the project."
  type        = string
  default     = "azure-ad-license-sync"
}

variable "tenant_id" {
  description = "Azure AD Tenant ID."
  type        = string
  sensitive   = true
}

variable "client_id" {
  description = "Azure AD Application Client ID."
  type        = string
  sensitive   = true
}

variable "client_secret" {
  description = "Azure AD Application Client Secret."
  type        = string
  sensitive   = true
}

variable "group_id" {
  description = "Azure AD Group ID to sync."
  type        = string
}

variable "extension_app_id" {
  description = "The ID of the application that owns the extension attribute."
  type        = string
}

variable "lambda_schedule_expression" {
  description = "The schedule expression for the CloudWatch event rule."
  type        = string
  default     = "rate(1 hour)"
}

variable "lambda_timeout" {
  description = "The timeout for the Lambda function in seconds."
  type        = number
  default     = 300
}

variable "lambda_memory_size" {
  description = "The memory size for the Lambda function in MB."
  type        = number
  default     = 128
}