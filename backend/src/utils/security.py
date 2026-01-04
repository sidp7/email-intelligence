"""
Security utilities for encryption, hashing, and token management.
"""
import hashlib
import secrets
import base64
from typing import Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
import boto3
from botocore.exceptions import ClientError
import logging

logger = logging.getLogger(__name__)


class EncryptionService:
    """
    Handles encryption/decryption using AWS KMS for key management.
    """

    def __init__(self, kms_key_id: str):
        """
        Initialize encryption service.

        Args:
            kms_key_id: AWS KMS key ID or alias
        """
        self.kms_client = boto3.client('kms')
        self.kms_key_id = kms_key_id

    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt data using AWS KMS.

        Args:
            plaintext: Data to encrypt

        Returns:
            Base64-encoded ciphertext

        Raises:
            Exception: If encryption fails
        """
        try:
            response = self.kms_client.encrypt(
                KeyId=self.kms_key_id,
                Plaintext=plaintext.encode('utf-8')
            )

            # Return base64-encoded ciphertext for storage
            ciphertext_blob = response['CiphertextBlob']
            return base64.b64encode(ciphertext_blob).decode('utf-8')

        except ClientError as e:
            logger.error(f"KMS encryption failed: {str(e)}")
            raise Exception("Failed to encrypt data")

    def decrypt(self, ciphertext_base64: str) -> str:
        """
        Decrypt data using AWS KMS.

        Args:
            ciphertext_base64: Base64-encoded ciphertext

        Returns:
            Decrypted plaintext

        Raises:
            Exception: If decryption fails
        """
        try:
            ciphertext_blob = base64.b64decode(ciphertext_base64)

            response = self.kms_client.decrypt(
                CiphertextBlob=ciphertext_blob
            )

            return response['Plaintext'].decode('utf-8')

        except ClientError as e:
            logger.error(f"KMS decryption failed: {str(e)}")
            raise Exception("Failed to decrypt data")


def hash_user_id(user_id: str, salt: Optional[str] = None) -> str:
    """
    Create a deterministic hash of user ID for logging and metrics.
    Never logs raw user IDs.

    Args:
        user_id: User identifier (email)
        salt: Optional salt (should be consistent per environment)

    Returns:
        SHA-256 hash (hex encoded)
    """
    if salt:
        data = f"{user_id}:{salt}"
    else:
        data = user_id

    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def generate_session_id() -> str:
    """
    Generate a cryptographically secure session ID (UUID v4 format).

    Returns:
        UUID v4 string
    """
    import uuid
    return str(uuid.uuid4())


def generate_secure_token(length: int = 32) -> str:
    """
    Generate a cryptographically secure random token.

    Args:
        length: Token length in bytes (default 32)

    Returns:
        URL-safe base64-encoded token
    """
    return secrets.token_urlsafe(length)


def constant_time_compare(a: str, b: str) -> bool:
    """
    Compare two strings in constant time to prevent timing attacks.

    Args:
        a: First string
        b: Second string

    Returns:
        True if strings match, False otherwise
    """
    return secrets.compare_digest(a, b)


def sanitize_log_data(data: dict) -> dict:
    """
    Remove sensitive fields from log data.

    Args:
        data: Dictionary to sanitize

    Returns:
        Sanitized dictionary
    """
    sensitive_keys = {
        'password',
        'token',
        'access_token',
        'refresh_token',
        'api_key',
        'secret',
        'authorization',
        'cookie',
        'session'
    }

    sanitized = {}
    for key, value in data.items():
        key_lower = key.lower()

        # Check if key contains sensitive terms
        if any(sensitive in key_lower for sensitive in sensitive_keys):
            sanitized[key] = '[REDACTED]'
        elif isinstance(value, dict):
            sanitized[key] = sanitize_log_data(value)
        elif isinstance(value, list):
            sanitized[key] = [
                sanitize_log_data(item) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            sanitized[key] = value

    return sanitized


def validate_rate_limit(user_id: str, limit_per_hour: int = 100) -> bool:
    """
    Check if user has exceeded rate limit.
    Note: This is a placeholder - actual implementation should use
    DynamoDB or ElastiCache for distributed rate limiting.

    Args:
        user_id: User identifier
        limit_per_hour: Maximum requests per hour

    Returns:
        True if under limit, False if exceeded
    """
    # TODO: Implement actual rate limiting with DynamoDB
    # Use GSI on timestamp + user_id to count requests in last hour
    # For MVP, return True (no enforcement)
    logger.warning("Rate limiting not yet implemented - returning True")
    return True


def derive_encryption_key(password: str, salt: bytes) -> bytes:
    """
    Derive an encryption key from a password using PBKDF2.
    Used for client-side encryption scenarios (future use).

    Args:
        password: Password to derive key from
        salt: Cryptographic salt

    Returns:
        32-byte encryption key
    """
    kdf = PBKDF2(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    return kdf.derive(password.encode('utf-8'))
