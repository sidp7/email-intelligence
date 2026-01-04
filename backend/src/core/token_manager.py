"""
Token management for OAuth credentials with DynamoDB storage.
"""
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
import json
import logging
from ..utils.security import EncryptionService, hash_user_id

logger = logging.getLogger(__name__)


class TokenManager:
    """
    Manages OAuth tokens with encrypted storage in DynamoDB.
    """

    def __init__(
        self,
        table_name: str,
        kms_key_id: str,
        region_name: str = 'us-east-1'
    ):
        """
        Initialize token manager.

        Args:
            table_name: DynamoDB table name
            kms_key_id: AWS KMS key ID for encryption
            region_name: AWS region
        """
        self.dynamodb = boto3.resource('dynamodb', region_name=region_name)
        self.table = self.dynamodb.Table(table_name)
        self.encryption = EncryptionService(kms_key_id=kms_key_id)

    def store_tokens(
        self,
        user_id: str,
        session_id: str,
        access_token: str,
        refresh_token: str,
        expires_in: int,
        scope: str,
        token_type: str = 'Bearer'
    ) -> None:
        """
        Store OAuth tokens encrypted in DynamoDB.

        Args:
            user_id: User email address
            session_id: Unique session identifier
            access_token: OAuth access token
            refresh_token: OAuth refresh token
            expires_in: Token expiration in seconds
            scope: Granted OAuth scopes
            token_type: Token type (usually 'Bearer')

        Raises:
            Exception: If storage fails
        """
        try:
            # Encrypt sensitive tokens
            encrypted_access = self.encryption.encrypt(access_token)
            encrypted_refresh = self.encryption.encrypt(refresh_token)

            # Calculate expiration timestamp
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
            expires_timestamp = int(expires_at.timestamp())

            # Store in DynamoDB
            self.table.put_item(
                Item={
                    'user_id': user_id,
                    'session_id': session_id,
                    'access_token': encrypted_access,
                    'refresh_token': encrypted_refresh,
                    'token_type': token_type,
                    'scope': scope,
                    'expires_at': expires_timestamp,
                    'created_at': int(datetime.utcnow().timestamp()),
                    'last_used_at': int(datetime.utcnow().timestamp())
                }
            )

            # Log without sensitive data
            logger.info(
                f"Stored tokens for user: {hash_user_id(user_id)}, "
                f"session: {session_id}"
            )

        except ClientError as e:
            logger.error(f"Failed to store tokens in DynamoDB: {str(e)}")
            raise Exception("Failed to store authentication tokens")

    def get_tokens(self, user_id: str, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve and decrypt OAuth tokens.

        Args:
            user_id: User email address
            session_id: Session identifier

        Returns:
            Dictionary with decrypted tokens or None if not found

        Raises:
            Exception: If retrieval or decryption fails
        """
        try:
            response = self.table.get_item(
                Key={
                    'user_id': user_id,
                    'session_id': session_id
                }
            )

            if 'Item' not in response:
                logger.warning(
                    f"No tokens found for user: {hash_user_id(user_id)}, "
                    f"session: {session_id}"
                )
                return None

            item = response['Item']

            # Check if token is expired
            expires_at = item['expires_at']
            if datetime.utcnow().timestamp() >= expires_at:
                logger.warning(
                    f"Token expired for user: {hash_user_id(user_id)}, "
                    f"session: {session_id}"
                )
                # Note: In production, attempt refresh_token flow here
                return None

            # Decrypt tokens
            access_token = self.encryption.decrypt(item['access_token'])
            refresh_token = self.encryption.decrypt(item['refresh_token'])

            # Update last_used_at timestamp
            self._update_last_used(user_id, session_id)

            return {
                'access_token': access_token,
                'refresh_token': refresh_token,
                'token_type': item.get('token_type', 'Bearer'),
                'scope': item['scope'],
                'expires_at': expires_at
            }

        except ClientError as e:
            logger.error(f"Failed to retrieve tokens from DynamoDB: {str(e)}")
            raise Exception("Failed to retrieve authentication tokens")

    def refresh_access_token(
        self,
        user_id: str,
        session_id: str,
        new_access_token: str,
        expires_in: int
    ) -> None:
        """
        Update access token after refresh.

        Args:
            user_id: User email address
            session_id: Session identifier
            new_access_token: New access token
            expires_in: New expiration in seconds

        Raises:
            Exception: If update fails
        """
        try:
            encrypted_access = self.encryption.encrypt(new_access_token)
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
            expires_timestamp = int(expires_at.timestamp())

            self.table.update_item(
                Key={
                    'user_id': user_id,
                    'session_id': session_id
                },
                UpdateExpression='SET access_token = :token, expires_at = :expires, last_used_at = :last_used',
                ExpressionAttributeValues={
                    ':token': encrypted_access,
                    ':expires': expires_timestamp,
                    ':last_used': int(datetime.utcnow().timestamp())
                }
            )

            logger.info(f"Refreshed access token for user: {hash_user_id(user_id)}")

        except ClientError as e:
            logger.error(f"Failed to refresh access token: {str(e)}")
            raise Exception("Failed to refresh access token")

    def delete_session(self, user_id: str, session_id: str) -> None:
        """
        Delete session and associated tokens (user logout).

        Args:
            user_id: User email address
            session_id: Session identifier

        Raises:
            Exception: If deletion fails
        """
        try:
            self.table.delete_item(
                Key={
                    'user_id': user_id,
                    'session_id': session_id
                }
            )

            logger.info(
                f"Deleted session for user: {hash_user_id(user_id)}, "
                f"session: {session_id}"
            )

        except ClientError as e:
            logger.error(f"Failed to delete session: {str(e)}")
            raise Exception("Failed to delete session")

    def delete_all_user_sessions(self, user_id: str) -> None:
        """
        Delete all sessions for a user (account deletion).

        Args:
            user_id: User email address

        Raises:
            Exception: If deletion fails
        """
        try:
            # Query all sessions for user
            response = self.table.query(
                KeyConditionExpression=Key('user_id').eq(user_id)
            )

            # Delete each session
            with self.table.batch_writer() as batch:
                for item in response.get('Items', []):
                    batch.delete_item(
                        Key={
                            'user_id': item['user_id'],
                            'session_id': item['session_id']
                        }
                    )

            logger.info(
                f"Deleted all sessions for user: {hash_user_id(user_id)} "
                f"({len(response.get('Items', []))} sessions)"
            )

        except ClientError as e:
            logger.error(f"Failed to delete user sessions: {str(e)}")
            raise Exception("Failed to delete user sessions")

    def _update_last_used(self, user_id: str, session_id: str) -> None:
        """
        Update last_used_at timestamp for session activity tracking.

        Args:
            user_id: User email address
            session_id: Session identifier
        """
        try:
            self.table.update_item(
                Key={
                    'user_id': user_id,
                    'session_id': session_id
                },
                UpdateExpression='SET last_used_at = :timestamp',
                ExpressionAttributeValues={
                    ':timestamp': int(datetime.utcnow().timestamp())
                }
            )
        except ClientError as e:
            # Non-critical operation, log but don't raise
            logger.warning(f"Failed to update last_used_at: {str(e)}")

    def validate_session(self, user_id: str, session_id: str) -> bool:
        """
        Validate that a session exists and is not expired.

        Args:
            user_id: User email address
            session_id: Session identifier

        Returns:
            True if session is valid, False otherwise
        """
        try:
            tokens = self.get_tokens(user_id, session_id)
            return tokens is not None
        except Exception as e:
            logger.error(f"Session validation failed: {str(e)}")
            return False
