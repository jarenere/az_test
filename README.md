# Azure AD License Sync Lambda

This project contains an AWS Lambda function that synchronizes Azure AD group membership to a custom user attribute (`license_enable`). Users who are members of a specified Azure AD group will have this attribute set to `true`, while all other users will have it set to `false`.

The project is built with Python and deployed using Terraform, with a CI/CD pipeline managed by GitHub Actions.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Project Structure](#project-structure)
- [Local Development](#local-development)
  - [Setup](#setup)
  - [Running Tests](#running-tests)
  - [Linting and Formatting](#linting-and-formatting)
- [Configuration](#configuration)
  - [AWS SSM Parameters](#aws-ssm-parameters)
  - [GitHub Secrets](#github-secrets)
- [Deployment](#deployment)
  - [Environments](#environments)
  - [Workflow](#workflow)

## Prerequisites

Before you begin, ensure you have the following:

- An **AWS Account** with permissions to create IAM roles, Lambda functions, CloudWatch rules, and SSM parameters.
- An **Azure AD Application** with the `User.ReadWrite.All` permission. You will need its Tenant ID, Client ID, and a Client Secret.
- An **Azure AD Group** ID that you want to synchronize.
- The **Application (client) ID** of the enterprise application that owns the custom extension attribute.

## Project Structure

The project is organized as follows:

```
.
├── .github/workflows/  # GitHub Actions CI/CD pipeline
│   └── cicd.yml
├── src/                # Lambda function source code
│   ├── main.py
│   └── requirements.txt
├── terraform/          # Terraform infrastructure-as-code
│   ├── main.tf
│   ├── variables.tf
│   └── outputs.tf
├── tests/              # Pytest unit tests
│   └── test_main.py
├── pyproject.toml      # Ruff configuration for linting and formatting
└── README.md           # This file
```

## Local Development

### Setup

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd <repository-name>
    ```

2.  **Set up a Python virtual environment:**
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r src/requirements.txt
    pip install pytest pytest-mock botocore
    ```

### Running Tests

To run the unit tests, execute the following command from the root of the project:

```bash
python -m pytest
```

### Linting and Formatting

This project uses `ruff` for linting and formatting.

- **Check for linting errors:**
  ```bash
  ruff check .
  ```
- **Format the code:**
  ```bash
  ruff format .
  ```

## Configuration

The application requires several secrets and configuration values to be stored in AWS Systems Manager (SSM) Parameter Store and GitHub Secrets.

### AWS SSM Parameters

The Terraform configuration will create the following SSM parameters. The values are provided to Terraform as variables during the deployment pipeline.

- `/${project_name}/${environment}/azure_tenant_id`
- `/${project_name}/${environment}/azure_client_id`
- `/${project_name}/${environment}/azure_client_secret`
- `/${project_name}/${environment}/azure_group_id`
- `/${project_name}/${environment}/azure_extension_app_id`

### GitHub Secrets

The GitHub Actions workflow requires the following secrets to be set in your repository's settings (`Settings > Secrets and variables > Actions`):

**For the `staging` environment:**

- `STAGING_AWS_ACCESS_KEY_ID`
- `STAGING_AWS_SECRET_ACCESS_KEY`
- `STAGING_TENANT_ID`
- `STAGING_CLIENT_ID`
- `STAGING_CLIENT_SECRET`
- `STAGING_GROUP_ID`
- `STAGING_EXTENSION_APP_ID`

**For the `production` environment:**

- `PROD_AWS_ACCESS_KEY_ID`
- `PROD_AWS_SECRET_ACCESS_KEY`
- `PROD_TENANT_ID`
- `PROD_CLIENT_ID`
- `PROD_CLIENT_SECRET`
- `PROD_GROUP_ID`
- `PROD_EXTENSION_APP_ID`
- `PROD_DEPLOY_APPROVAL`: A secret string required for the manual approval step before deploying to production.

## Deployment

Deployment is handled automatically by the GitHub Actions CI/CD pipeline defined in `.github/workflows/cicd.yml`.

### Environments

The pipeline is configured to deploy to two environments:

1.  **Staging**: Deployed automatically on every push to the `main` branch.
2.  **Production**: Deployed after the staging deployment succeeds and requires manual approval.

### Workflow

The pipeline consists of the following jobs:

1.  **`lint-and-test`**: Runs on every push and pull request to `main`. It installs dependencies, lints, formats, and runs tests.
2.  **`deploy-staging`**: Runs on a push to `main`. It configures AWS credentials and uses Terraform to deploy the application to the staging environment.
3.  **`deploy-production`**: Runs after `deploy-staging` is complete. It requires a manual approval step before proceeding to deploy the application to the production environment.