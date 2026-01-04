"""
Input validation utilities.
"""
import re
from typing import Dict, Optional, Any
from datetime import datetime, timedelta


EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
UUID_REGEX = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$', re.IGNORECASE)


class ValidationError(Exception):
    """Custom validation exception."""
    def __init__(self, errors: Dict[str, str]):
        self.errors = errors
        super().__init__(str(errors))


def validate_email(email: str) -> bool:
    """Validate email format."""
    if not email or len(email) > 254:
        return False
    return bool(EMAIL_REGEX.match(email))


def validate_uuid(uuid_str: str) -> bool:
    """Validate UUID v4 format."""
    if not uuid_str:
        return False
    return bool(UUID_REGEX.match(uuid_str))


def validate_time_range_days(days: Any) -> int:
    """
    Validate and sanitize time range in days.

    Args:
        days: Input value to validate

    Returns:
        Validated integer value

    Raises:
        ValueError: If validation fails
    """
    try:
        days_int = int(days)
    except (TypeError, ValueError):
        raise ValueError("time_range_days must be an integer")

    if days_int < 1:
        raise ValueError("time_range_days must be at least 1")

    if days_int > 60:
        raise ValueError("time_range_days cannot exceed 60")

    return days_int


def validate_query_text(query: str, max_length: int = 500) -> str:
    """
    Validate and sanitize query text.

    Args:
        query: Query string to validate
        max_length: Maximum allowed length

    Returns:
        Sanitized query string

    Raises:
        ValueError: If validation fails
    """
    if not query or not isinstance(query, str):
        raise ValueError("query must be a non-empty string")

    query_stripped = query.strip()

    if len(query_stripped) == 0:
        raise ValueError("query cannot be empty or whitespace only")

    if len(query_stripped) > max_length:
        raise ValueError(f"query cannot exceed {max_length} characters")

    # Basic sanitization - prevent control characters
    if any(ord(char) < 32 and char not in ['\n', '\r', '\t'] for char in query_stripped):
        raise ValueError("query contains invalid control characters")

    return query_stripped


def validate_auth_code(code: str) -> str:
    """
    Validate OAuth authorization code.

    Args:
        code: Authorization code to validate

    Returns:
        Validated code

    Raises:
        ValueError: If validation fails
    """
    if not code or not isinstance(code, str):
        raise ValueError("code must be a non-empty string")

    code_stripped = code.strip()

    if len(code_stripped) == 0:
        raise ValueError("code cannot be empty")

    # Google OAuth codes are typically long Base64-like strings
    if len(code_stripped) < 20 or len(code_stripped) > 2048:
        raise ValueError("code format is invalid")

    return code_stripped


def validate_session_id(session_id: str) -> str:
    """
    Validate session ID format (UUID v4).

    Args:
        session_id: Session ID to validate

    Returns:
        Validated session ID

    Raises:
        ValueError: If validation fails
    """
    if not session_id or not isinstance(session_id, str):
        raise ValueError("session_id must be a non-empty string")

    if not validate_uuid(session_id):
        raise ValueError("session_id must be a valid UUID v4")

    return session_id


def validate_platform(platform: str) -> str:
    """
    Validate platform identifier.

    Args:
        platform: Platform string to validate

    Returns:
        Validated platform

    Raises:
        ValueError: If validation fails
    """
    valid_platforms = ['android', 'ios', 'web']

    if not platform or not isinstance(platform, str):
        raise ValueError("platform must be a non-empty string")

    platform_lower = platform.lower().strip()

    if platform_lower not in valid_platforms:
        raise ValueError(f"platform must be one of: {', '.join(valid_platforms)}")

    return platform_lower


def sanitize_filename(filename: str, max_length: int = 255) -> str:
    """
    Sanitize filename to prevent path traversal and injection attacks.

    Args:
        filename: Original filename
        max_length: Maximum allowed length

    Returns:
        Sanitized filename

    Raises:
        ValueError: If validation fails
    """
    if not filename or not isinstance(filename, str):
        raise ValueError("filename must be a non-empty string")

    # Remove path components
    filename = filename.split('/')[-1].split('\\')[-1]

    # Remove or replace dangerous characters
    filename = re.sub(r'[^\w\s\-\.]', '_', filename)

    # Prevent multiple dots (potential extension spoofing)
    filename = re.sub(r'\.{2,}', '.', filename)

    # Trim whitespace
    filename = filename.strip()

    if len(filename) == 0:
        raise ValueError("filename is empty after sanitization")

    if len(filename) > max_length:
        # Preserve extension
        parts = filename.rsplit('.', 1)
        if len(parts) == 2:
            name, ext = parts
            max_name_len = max_length - len(ext) - 1
            filename = name[:max_name_len] + '.' + ext
        else:
            filename = filename[:max_length]

    return filename


def validate_attachment_size(size_bytes: int, max_size_mb: int = 10) -> None:
    """
    Validate attachment size.

    Args:
        size_bytes: File size in bytes
        max_size_mb: Maximum allowed size in MB

    Raises:
        ValueError: If size exceeds limit
    """
    max_bytes = max_size_mb * 1024 * 1024

    if size_bytes <= 0:
        raise ValueError("attachment size must be positive")

    if size_bytes > max_bytes:
        raise ValueError(f"attachment size exceeds maximum of {max_size_mb}MB")


def validate_mime_type(mime_type: str) -> str:
    """
    Validate and whitelist MIME types for attachment processing.

    Args:
        mime_type: MIME type to validate

    Returns:
        Validated MIME type

    Raises:
        ValueError: If MIME type is not supported
    """
    allowed_types = {
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',  # .docx
        'application/msword',  # .doc (legacy)
        'text/plain',
        'text/html',
        'text/csv'
    }

    if not mime_type or not isinstance(mime_type, str):
        raise ValueError("mime_type must be a non-empty string")

    mime_type_lower = mime_type.lower().strip()

    if mime_type_lower not in allowed_types:
        raise ValueError(
            f"unsupported MIME type: {mime_type}. "
            f"Supported types: PDF, DOCX, DOC, TXT, HTML, CSV"
        )

    return mime_type_lower
