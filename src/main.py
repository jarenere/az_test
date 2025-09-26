"""
Lambda function to synchronize Azure AD group membership to a user attribute.
"""

import logging
import os

import boto3
import msal
import requests

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Configuration will be fetched from these environment variables
# The values will be the names of the SSM parameters
TENANT_ID_SSM_PARAM = os.environ.get("TENANT_ID_SSM_PARAM")
CLIENT_ID_SSM_PARAM = os.environ.get("CLIENT_ID_SSM_PARAM")
CLIENT_SECRET_SSM_PARAM = os.environ.get("CLIENT_SECRET_SSM_PARAM")
GROUP_ID_SSM_PARAM = os.environ.get("GROUP_ID_SSM_PARAM")
EXTENSION_APP_ID_SSM_PARAM = os.environ.get("EXTENSION_APP_ID_SSM_PARAM")


def get_ssm_parameter(param_name):
    """
    Fetches a parameter from AWS Systems Manager Parameter Store.
    """
    logger.info("Fetching parameter: %s", param_name)
    ssm = boto3.client("ssm")
    try:
        parameter = ssm.get_parameter(Name=param_name, WithDecryption=True)
        return parameter["Parameter"]["Value"]
    except Exception as e:
        logger.error("Failed to fetch parameter %s: %s", param_name, e)
        raise


def get_access_token(tenant_id, client_id, client_secret):
    """
    Acquires an access token from Azure AD.
    """
    logger.info("Acquiring access token")
    authority = f"https://login.microsoftonline.com/{tenant_id}"
    app = msal.ConfidentialClientApplication(client_id, authority=authority, client_credential=client_secret)
    result = app.acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])
    if "access_token" not in result:
        logger.error("Failed to acquire access token: %s", result.get("error_description"))
        raise Exception("Failed to acquire access token")
    return result["access_token"]


def get_group_members(access_token, group_id):
    """
    Fetches all members of a specific Azure AD group.
    """
    logger.info("Fetching group members for group: %s", group_id)
    headers = {"Authorization": f"Bearer {access_token}"}
    url = f"https://graph.microsoft.com/v1.0/groups/{group_id}/members?$select=id"
    members = set()
    while url:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        for user in data.get("value", []):
            members.add(user["id"])
        url = data.get("@odata.nextLink")
    logger.info("Found %d group members", len(members))
    return members


def get_all_users(access_token):
    """
    Fetches all users in the Azure AD tenant.
    """
    logger.info("Fetching all users")
    headers = {"Authorization": f"Bearer {access_token}"}
    url = "https://graph.microsoft.com/v1.0/users?$select=id"
    users = []
    while url:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        users.extend(data.get("value", []))
        url = data.get("@odata.nextLink")
    logger.info("Found %d total users", len(users))
    return users


def update_user_license_attribute(access_token, user_id, value, extension_app_id):
    """
    Updates the 'license_enable' attribute for a user.
    The attribute name is dynamically constructed based on the extension_app_id.
    """
    extension_attribute_name = f"extension_{extension_app_id.replace('-', '')}_license_enable"
    logger.info("Updating user %s, setting %s to %s", user_id, extension_attribute_name, value)
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    url = f"https://graph.microsoft.com/v1.0/users/{user_id}"
    data = {extension_attribute_name: value}
    response = requests.patch(url, headers=headers, json=data)
    try:
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        logger.error("Failed to update user %s: %s", user_id, e.response.text)
        raise


def lambda_handler(event, context):
    """
    Main Lambda handler function.
    """
    logger.info("Starting license synchronization process")
    try:
        # Fetch configuration from SSM
        tenant_id = get_ssm_parameter(TENANT_ID_SSM_PARAM)
        client_id = get_ssm_parameter(CLIENT_ID_SSM_PARAM)
        client_secret = get_ssm_parameter(CLIENT_SECRET_SSM_PARAM)
        group_id = get_ssm_parameter(GROUP_ID_SSM_PARAM)
        extension_app_id = get_ssm_parameter(EXTENSION_APP_ID_SSM_PARAM)

        # Get access token
        access_token = get_access_token(tenant_id, client_id, client_secret)

        # Get group members and all users
        group_members = get_group_members(access_token, group_id)
        all_users = get_all_users(access_token)

        # Update user attributes
        for user in all_users:
            user_id = user["id"]
            should_have_license = user_id in group_members
            update_user_license_attribute(access_token, user_id, should_have_license, extension_app_id)

        logger.info("License synchronization process completed successfully")
        return {"statusCode": 200, "body": "Success"}

    except Exception as e:
        logger.error("An error occurred: %s", e)
        return {"statusCode": 500, "body": f"Error: {str(e)}"}
