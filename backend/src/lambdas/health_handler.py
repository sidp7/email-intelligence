"""
Lambda handler for health check endpoint.
"""
import json
import logging
from typing import Dict, Any
from datetime import datetime

from ..utils.response import success_response

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Health check endpoint.

    Returns service status and version information.
    """
    try:
        health_data = {
            'status': 'healthy',
            'service': 'email-intelligence-api',
            'version': '1.0.0',
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'environment': 'production'
        }

        return success_response(health_data)

    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            'statusCode': 503,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({
                'status': 'unhealthy',
                'error': str(e)
            })
        }
