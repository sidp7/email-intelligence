"""
AWS Secrets Manager integration for secure credential storage.
"""
import json
import boto3
from botocore.exceptions import ClientError
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class SecretsService:
    """
    Manages retrieval of secrets from AWS Secrets Manager.
    Implements caching to reduce API calls and costs.
    """

    def __init__(self, region_name: str = 'us-east-1'):
        """
        Initialize Secrets Manager client.

        Args:
            region_name: AWS region (default us-east-1)
        """
        self.client = boto3.client('secretsmanager', region_name=region_name)
        self._cache: Dict[str, Any] = {}

    def get_secret(self, secret_name: str, use_cache: bool = True) -> Dict[str, Any]:
        """
        Retrieve secret from AWS Secrets Manager.

        Args:
            secret_name: Name or ARN of the secret
            use_cache: Use cached value if available (default True)

        Returns:
            Parsed secret as dictionary

        Raises:
            Exception: If secret retrieval fails
        """
        # Check cache first
        if use_cache and secret_name in self._cache:
            logger.info(f"Using cached secret: {secret_name}")
            return self._cache[secret_name]

        try:
            logger.info(f"Fetching secret from Secrets Manager: {secret_name}")
            response = self.client.get_secret_value(SecretId=secret_name)

            # Parse secret string
            if 'SecretString' in response:
                secret = json.loads(response['SecretString'])
            else:
                raise Exception(f"Secret {secret_name} does not contain SecretString")

            # Cache the secret
            self._cache[secret_name] = secret
            return secret

        except ClientError as e:
            error_code = e.response['Error']['Code']

            if error_code == 'ResourceNotFoundException':
                logger.error(f"Secret not found: {secret_name}")
                raise Exception(f"Secret {secret_name} does not exist")

            elif error_code == 'InvalidRequestException':
                logger.error(f"Invalid request for secret: {secret_name}")
                raise Exception(f"Invalid request for secret {secret_name}")

            elif error_code == 'InvalidParameterException':
                logger.error(f"Invalid parameter for secret: {secret_name}")
                raise Exception(f"Invalid parameter for secret {secret_name}")

            elif error_code == 'DecryptionFailure':
                logger.error(f"Decryption failed for secret: {secret_name}")
                raise Exception(f"Cannot decrypt secret {secret_name}")

            elif error_code == 'InternalServiceError':
                logger.error(f"AWS service error retrieving secret: {secret_name}")
                raise Exception(f"AWS service error retrieving secret {secret_name}")

            else:
                logger.error(f"Unexpected error retrieving secret {secret_name}: {str(e)}")
                raise Exception(f"Failed to retrieve secret {secret_name}")

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse secret JSON for {secret_name}: {str(e)}")
            raise Exception(f"Secret {secret_name} is not valid JSON")

    def get_oauth_config(self) -> Dict[str, str]:
        """
        Get Google OAuth configuration.

        Returns:
            Dictionary with client_id, client_secret, redirect_uri

        Raises:
            Exception: If secret retrieval or validation fails
        """
        secret = self.get_secret('email-intelligence/oauth')

        required_keys = ['client_id', 'client_secret', 'redirect_uri']
        for key in required_keys:
            if key not in secret:
                raise Exception(f"OAuth secret missing required key: {key}")

        return {
            'client_id': secret['client_id'],
            'client_secret': secret['client_secret'],
            'redirect_uri': secret['redirect_uri']
        }

    def get_llm_config(self) -> Dict[str, str]:
        """
        Get LLM API configuration.

        Returns:
            Dictionary with provider, api_key, and optional model

        Raises:
            Exception: If secret retrieval or validation fails
        """
        secret = self.get_secret('email-intelligence/llm')

        required_keys = ['provider', 'api_key']
        for key in required_keys:
            if key not in secret:
                raise Exception(f"LLM secret missing required key: {key}")

        return {
            'provider': secret['provider'],
            'api_key': secret['api_key'],
            'model': secret.get('model', 'claude-3-5-sonnet-20241022')  # Default model
        }

    def invalidate_cache(self, secret_name: Optional[str] = None) -> None:
        """
        Invalidate cached secrets.

        Args:
            secret_name: Specific secret to invalidate, or None to clear all
        """
        if secret_name:
            self._cache.pop(secret_name, None)
            logger.info(f"Invalidated cache for secret: {secret_name}")
        else:
            self._cache.clear()
            logger.info("Cleared all secret cache")


# Singleton instance for Lambda function reuse
_secrets_service: Optional[SecretsService] = None


def get_secrets_service(region_name: str = 'us-east-1') -> SecretsService:
    """
    Get or create singleton SecretsService instance.

    Args:
        region_name: AWS region

    Returns:
        SecretsService instance
    """
    global _secrets_service

    if _secrets_service is None:
        _secrets_service = SecretsService(region_name=region_name)

    return _secrets_service
