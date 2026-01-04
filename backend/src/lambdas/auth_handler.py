"""
Lambda handler for OAuth authentication flow.
Handles authorization code exchange and token storage.
"""
import json
import os
import logging
from typing import Dict, Any

from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request

from ..core.token_manager import TokenManager
from ..services.secrets_service import get_secrets_service
from ..utils.response import success_response, error_response
from ..utils.validators import validate_auth_code, validate_platform, ValidationError
from ..utils.security import generate_session_id, hash_user_id

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
DYNAMODB_TABLE = os.environ.get('DYNAMODB_TABLE', 'email-intelligence-users')
KMS_KEY_ID = os.environ.get('KMS_KEY_ID', 'alias/email-intelligence')
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle OAuth callback and token exchange.

    Expected request body:
    {
        "code": "authorization_code_from_google",
        "platform": "android"
    }

    Response:
    {
        "session_id": "uuid",
        "user_email": "user@example.com",
        "expires_at": timestamp
    }
    """
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))

        # Validate inputs
        try:
            auth_code = validate_auth_code(body.get('code', ''))
            platform = validate_platform(body.get('platform', ''))
        except ValueError as e:
            return error_response(str(e), status_code=400)

        logger.info(f"Processing OAuth callback for platform: {platform}")

        # Get OAuth configuration from Secrets Manager
        secrets_service = get_secrets_service(region_name=AWS_REGION)
        oauth_config = secrets_service.get_oauth_config()

        # Exchange authorization code for tokens
        tokens = exchange_code_for_tokens(auth_code, oauth_config)

        if not tokens:
            return error_response(
                "Failed to exchange authorization code for tokens",
                status_code=400,
                error_code="AUTH_EXCHANGE_FAILED"
            )

        # Get user email from access token
        user_email = get_user_email_from_token(tokens['access_token'])

        if not user_email:
            return error_response(
                "Failed to retrieve user email",
                status_code=500,
                error_code="USER_EMAIL_RETRIEVAL_FAILED"
            )

        # Generate session ID
        session_id = generate_session_id()

        # Store tokens in DynamoDB
        token_manager = TokenManager(
            table_name=DYNAMODB_TABLE,
            kms_key_id=KMS_KEY_ID,
            region_name=AWS_REGION
        )

        token_manager.store_tokens(
            user_id=user_email,
            session_id=session_id,
            access_token=tokens['access_token'],
            refresh_token=tokens['refresh_token'],
            expires_in=tokens['expires_in'],
            scope=tokens['scope'],
            token_type=tokens.get('token_type', 'Bearer')
        )

        logger.info(f"Successfully authenticated user: {hash_user_id(user_email)}")

        # Return session info to client
        return success_response({
            'session_id': session_id,
            'user_email': user_email,
            'expires_at': tokens['expires_in']  # Seconds from now
        })

    except json.JSONDecodeError:
        return error_response(
            "Invalid JSON in request body",
            status_code=400,
            error_code="INVALID_JSON"
        )

    except Exception as e:
        logger.error(f"Authentication failed: {str(e)}", exc_info=True)
        return error_response(
            "Authentication failed",
            status_code=500,
            error_code="INTERNAL_ERROR"
        )


def exchange_code_for_tokens(
    auth_code: str,
    oauth_config: Dict[str, str]
) -> Dict[str, Any]:
    """
    Exchange authorization code for access and refresh tokens.

    Args:
        auth_code: Authorization code from OAuth flow
        oauth_config: OAuth configuration with client_id, client_secret, redirect_uri

    Returns:
        Dictionary with tokens or None if exchange fails
    """
    try:
        # Note: In production, use google-auth-oauthlib for proper OAuth flow
        # For this implementation, we'll use requests directly

        import requests

        token_url = 'https://oauth2.googleapis.com/token'

        data = {
            'code': auth_code,
            'client_id': oauth_config['client_id'],
            'client_secret': oauth_config['client_secret'],
            'redirect_uri': oauth_config['redirect_uri'],
            'grant_type': 'authorization_code'
        }

        response = requests.post(token_url, data=data)

        if response.status_code != 200:
            logger.error(f"Token exchange failed: {response.text}")
            return None

        tokens = response.json()

        return {
            'access_token': tokens['access_token'],
            'refresh_token': tokens.get('refresh_token', ''),
            'expires_in': tokens.get('expires_in', 3600),
            'scope': tokens.get('scope', ''),
            'token_type': tokens.get('token_type', 'Bearer')
        }

    except Exception as e:
        logger.error(f"Failed to exchange auth code: {str(e)}")
        return None


def get_user_email_from_token(access_token: str) -> str:
    """
    Get user email from access token using Google UserInfo API.

    Args:
        access_token: OAuth access token

    Returns:
        User email address or None if retrieval fails
    """
    try:
        import requests

        userinfo_url = 'https://www.googleapis.com/oauth2/v2/userinfo'
        headers = {'Authorization': f'Bearer {access_token}'}

        response = requests.get(userinfo_url, headers=headers)

        if response.status_code != 200:
            logger.error(f"UserInfo request failed: {response.text}")
            return None

        userinfo = response.json()
        return userinfo.get('email')

    except Exception as e:
        logger.error(f"Failed to get user email: {str(e)}")
        return None
