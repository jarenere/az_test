"""
Unit tests for the Lambda function.
"""

import os
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from src import main


@pytest.fixture(autouse=True)
def set_environment_variables():
    """
    Sets the necessary environment variables for the tests.
    """
    os.environ["TENANT_ID_SSM_PARAM"] = "tenant_id"
    os.environ["CLIENT_ID_SSM_PARAM"] = "client_id"
    os.environ["CLIENT_SECRET_SSM_PARAM"] = "client_secret"
    os.environ["GROUP_ID_SSM_PARAM"] = "group_id"
    os.environ["EXTENSION_APP_ID_SSM_PARAM"] = "extension_app_id"
    yield
    del os.environ["TENANT_ID_SSM_PARAM"]
    del os.environ["CLIENT_ID_SSM_PARAM"]
    del os.environ["CLIENT_SECRET_SSM_PARAM"]
    del os.environ["GROUP_ID_SSM_PARAM"]
    del os.environ["EXTENSION_APP_ID_SSM_PARAM"]


@patch("src.main.boto3.client")
def test_get_ssm_parameter_success(mock_boto3_client):
    """
    Tests successful retrieval of a parameter from SSM.
    """
    mock_ssm = MagicMock()
    mock_ssm.get_parameter.return_value = {"Parameter": {"Value": "test_value"}}
    mock_boto3_client.return_value = mock_ssm

    value = main.get_ssm_parameter("test_param")
    assert value == "test_value"
    mock_ssm.get_parameter.assert_called_once_with(Name="test_param", WithDecryption=True)


@patch("src.main.boto3.client")
def test_get_ssm_parameter_failure(mock_boto3_client):
    """
    Tests failure to retrieve a parameter from SSM.
    """
    mock_ssm = MagicMock()
    mock_ssm.get_parameter.side_effect = ClientError({"Error": {"Code": "ParameterNotFound"}}, "GetParameter")
    mock_boto3_client.return_value = mock_ssm

    with pytest.raises(ClientError):
        main.get_ssm_parameter("test_param")


@patch("src.main.msal.ConfidentialClientApplication")
def test_get_access_token_success(mock_msal_app):
    """
    Tests successful acquisition of an access token.
    """
    mock_app_instance = MagicMock()
    mock_app_instance.acquire_token_for_client.return_value = {"access_token": "test_token"}
    mock_msal_app.return_value = mock_app_instance

    token = main.get_access_token("tenant", "client", "secret")
    assert token == "test_token"


@patch("src.main.msal.ConfidentialClientApplication")
def test_get_access_token_failure(mock_msal_app):
    """
    Tests failure to acquire an access token.
    """
    mock_app_instance = MagicMock()
    mock_app_instance.acquire_token_for_client.return_value = {"error": "invalid_client"}
    mock_msal_app.return_value = mock_app_instance

    with pytest.raises(Exception, match="Failed to acquire access token"):
        main.get_access_token("tenant", "client", "secret")


@patch("src.main.requests.get")
def test_get_group_members(mock_requests_get):
    """
    Tests fetching group members.
    """
    mock_response = MagicMock()
    mock_response.json.return_value = {"value": [{"id": "user1"}, {"id": "user2"}]}
    mock_requests_get.return_value = mock_response

    members = main.get_group_members("token", "group_id")
    assert members == {"user1", "user2"}


@patch("src.main.requests.get")
def test_get_all_users(mock_requests_get):
    """
    Tests fetching all users.
    """
    mock_response = MagicMock()
    mock_response.json.return_value = {"value": [{"id": "user1"}, {"id": "user2"}, {"id": "user3"}]}
    mock_requests_get.return_value = mock_response

    users = main.get_all_users("token")
    assert len(users) == 3


@patch("src.main.requests.patch")
def test_update_user_license_attribute(mock_requests_patch):
    """
    Tests updating a user's attribute.
    """
    extension_app_id = "12345678-1234-1234-1234-123456789012"
    main.update_user_license_attribute("token", "user1", True, extension_app_id)
    mock_requests_patch.assert_called_once()
    args, kwargs = mock_requests_patch.call_args
    assert kwargs["json"] == {f"extension_{extension_app_id.replace('-', '')}_license_enable": True}


@patch("src.main.get_ssm_parameter")
@patch("src.main.get_access_token")
@patch("src.main.get_group_members")
@patch("src.main.get_all_users")
@patch("src.main.update_user_license_attribute")
def test_lambda_handler_success(
    mock_update, mock_get_all_users, mock_get_group_members, mock_get_access_token, mock_get_ssm
):
    """
    Tests the main lambda handler success path.
    """
    mock_get_ssm.side_effect = ["tenant", "client", "secret", "group", "ext_app_id"]
    mock_get_access_token.return_value = "token"
    mock_get_group_members.return_value = {"user1"}
    mock_get_all_users.return_value = [{"id": "user1"}, {"id": "user2"}]

    result = main.lambda_handler({}, {})

    assert result["statusCode"] == 200
    assert mock_update.call_count == 2
    mock_update.assert_any_call("token", "user1", True, "ext_app_id")
    mock_update.assert_any_call("token", "user2", False, "ext_app_id")


@patch("src.main.get_ssm_parameter")
def test_lambda_handler_ssm_failure(mock_get_ssm):
    """
    Tests the lambda handler when SSM fails.
    """
    mock_get_ssm.side_effect = Exception("SSM Error")
    result = main.lambda_handler({}, {})
    assert result["statusCode"] == 500
    assert "SSM Error" in result["body"]