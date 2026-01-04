"""
Lambda handler for email query processing.
Combines Gmail search, deterministic filtering, and LLM summarization.
"""
import json
import os
import logging
from typing import Dict, Any
from datetime import datetime

from ..core.token_manager import TokenManager
from ..core.gmail_client import GmailClient
from ..core.query_processor import QueryProcessor
from ..services.llm_service import LLMService
from ..services.secrets_service import get_secrets_service
from ..utils.response import success_response, error_response
from ..utils.validators import (
    validate_session_id,
    validate_query_text,
    validate_time_range_days,
    ValidationError
)
from ..utils.security import hash_user_id, validate_rate_limit

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
DYNAMODB_TABLE = os.environ.get('DYNAMODB_TABLE', 'email-intelligence-users')
KMS_KEY_ID = os.environ.get('KMS_KEY_ID', 'alias/email-intelligence')
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
RATE_LIMIT_PER_HOUR = int(os.environ.get('RATE_LIMIT_PER_HOUR', '100'))
MAX_QUERY_TIME_DAYS = int(os.environ.get('MAX_QUERY_TIME_DAYS', '60'))


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle email query requests.

    Expected request body:
    {
        "session_id": "uuid",
        "query": "natural language query",
        "time_range_days": 30  # optional, default 30
    }

    Response:
    {
        "summary": "AI-generated summary",
        "count": 42,
        "senders": [
            {"email": "sender@example.com", "count": 10},
            ...
        ],
        "highlights": [
            "Key insight 1",
            "Key insight 2",
            ...
        ],
        "processing_time_ms": 1234
    }
    """
    request_start = datetime.utcnow()

    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))

        # Validate inputs
        try:
            session_id = validate_session_id(body.get('session_id', ''))
            query = validate_query_text(body.get('query', ''))
            time_range_days = validate_time_range_days(
                body.get('time_range_days', 30)
            )

            # Enforce maximum time range
            if time_range_days > MAX_QUERY_TIME_DAYS:
                time_range_days = MAX_QUERY_TIME_DAYS

        except ValueError as e:
            return error_response(str(e), status_code=400)

        logger.info(f"Processing query: {query[:100]}... (session: {session_id})")

        # Get tokens from DynamoDB
        token_manager = TokenManager(
            table_name=DYNAMODB_TABLE,
            kms_key_id=KMS_KEY_ID,
            region_name=AWS_REGION
        )

        # Extract user_id from session
        # Note: In production, session_id should map to user_id
        # For simplicity, we'll require user_id in body or derive from session
        user_id = body.get('user_id')  # Should be user's email

        if not user_id:
            return error_response(
                "user_id required",
                status_code=400,
                error_code="MISSING_USER_ID"
            )

        # Check rate limit
        if not validate_rate_limit(user_id, RATE_LIMIT_PER_HOUR):
            return error_response(
                f"Rate limit exceeded. Maximum {RATE_LIMIT_PER_HOUR} requests per hour.",
                status_code=429,
                error_code="RATE_LIMIT_EXCEEDED"
            )

        # Retrieve tokens
        tokens = token_manager.get_tokens(user_id, session_id)

        if not tokens:
            return error_response(
                "Invalid or expired session",
                status_code=401,
                error_code="INVALID_SESSION"
            )

        # Initialize Gmail client
        gmail_client = GmailClient(access_token=tokens['access_token'])

        # Initialize LLM service
        secrets_service = get_secrets_service(region_name=AWS_REGION)
        llm_config = secrets_service.get_llm_config()

        llm_service = LLMService(
            provider=llm_config['provider'],
            api_key=llm_config['api_key'],
            model=llm_config.get('model')
        )

        # Initialize query processor
        query_processor = QueryProcessor(
            gmail_client=gmail_client,
            llm_service=llm_service
        )

        # Process query
        result = query_processor.process_query(
            query=query,
            time_range_days=time_range_days,
            max_emails=100  # Hard-coded for MVP
        )

        # Log successful processing (without sensitive data)
        logger.info(
            f"Query processed successfully for user: {hash_user_id(user_id)}, "
            f"found {result['count']} emails, "
            f"took {result['processing_time_ms']}ms"
        )

        return success_response(result)

    except json.JSONDecodeError:
        return error_response(
            "Invalid JSON in request body",
            status_code=400,
            error_code="INVALID_JSON"
        )

    except Exception as e:
        logger.error(f"Query processing failed: {str(e)}", exc_info=True)

        # Return generic error to client, detailed logs in CloudWatch
        return error_response(
            "Failed to process query",
            status_code=500,
            error_code="INTERNAL_ERROR"
        )
