"""
Standardized API response utilities.
"""
import json
from typing import Any, Dict, Optional
from datetime import datetime


def success_response(
    data: Any,
    status_code: int = 200,
    headers: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Create a standardized success response.

    Args:
        data: Response payload
        status_code: HTTP status code (default 200)
        headers: Optional additional headers

    Returns:
        API Gateway response dictionary
    """
    default_headers = {
        'Content-Type': 'application/json',
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains'
    }

    if headers:
        default_headers.update(headers)

    return {
        'statusCode': status_code,
        'headers': default_headers,
        'body': json.dumps({
            'success': True,
            'data': data,
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        })
    }


def error_response(
    error_message: str,
    status_code: int = 400,
    error_code: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create a standardized error response.

    Args:
        error_message: Human-readable error message
        status_code: HTTP status code (default 400)
        error_code: Machine-readable error code
        details: Optional additional error details

    Returns:
        API Gateway response dictionary
    """
    headers = {
        'Content-Type': 'application/json',
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains'
    }

    error_body = {
        'success': False,
        'error': {
            'message': error_message,
            'code': error_code or f'ERR_{status_code}',
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        }
    }

    if details:
        error_body['error']['details'] = details

    return {
        'statusCode': status_code,
        'headers': headers,
        'body': json.dumps(error_body)
    }


def validation_error_response(errors: Dict[str, str]) -> Dict[str, Any]:
    """
    Create a validation error response.

    Args:
        errors: Dictionary of field-level validation errors

    Returns:
        API Gateway response dictionary
    """
    return error_response(
        error_message='Validation failed',
        status_code=400,
        error_code='VALIDATION_ERROR',
        details={'fields': errors}
    )
