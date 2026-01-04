"""
Query processor that combines Gmail search, deterministic filtering,
and LLM summarization.
"""
import re
from typing import Dict, List, Any, Optional
from datetime import datetime
from collections import Counter
import logging

from .gmail_client import GmailClient
from ..services.llm_service import LLMService

logger = logging.getLogger(__name__)


class QueryProcessor:
    """
    Process natural language queries against Gmail data.
    Combines deterministic logic with LLM intelligence.
    """

    def __init__(
        self,
        gmail_client: GmailClient,
        llm_service: LLMService
    ):
        """
        Initialize query processor.

        Args:
            gmail_client: Authenticated Gmail client
            llm_service: LLM service for summarization
        """
        self.gmail_client = gmail_client
        self.llm_service = llm_service

    def process_query(
        self,
        query: str,
        time_range_days: int = 30,
        max_emails: int = 100
    ) -> Dict[str, Any]:
        """
        Process natural language email query.

        Args:
            query: User's natural language query
            time_range_days: Time range to search (default 30 days)
            max_emails: Maximum emails to process (default 100)

        Returns:
            Dictionary with results including count, senders, summary, highlights
        """
        start_time = datetime.utcnow()

        try:
            # Extract search parameters from natural language
            search_params = self._extract_search_parameters(query)

            # Build Gmail search query
            gmail_query = self._build_gmail_query(search_params)

            logger.info(f"Executing Gmail query: {gmail_query}")

            # Fetch emails from Gmail
            emails = self.gmail_client.search_emails(
                query=gmail_query,
                max_results=max_emails,
                time_range_days=time_range_days
            )

            logger.info(f"Retrieved {len(emails)} emails")

            # Apply deterministic filtering
            filtered_emails = self._filter_emails(emails, search_params)

            # Calculate deterministic metrics
            count = len(filtered_emails)
            senders = self._calculate_sender_stats(filtered_emails)

            # Generate LLM-enhanced response
            result = self.llm_service.process_query(
                emails=filtered_emails,
                query=query,
                deterministic_count=count,
                deterministic_senders=senders
            )

            # Add timing information
            end_time = datetime.utcnow()
            processing_time_ms = int((end_time - start_time).total_seconds() * 1000)
            result['processing_time_ms'] = processing_time_ms

            return result

        except Exception as e:
            logger.error(f"Query processing failed: {str(e)}")
            raise

    def _extract_search_parameters(self, query: str) -> Dict[str, Any]:
        """
        Extract search parameters from natural language query.

        Args:
            query: Natural language query

        Returns:
            Dictionary of search parameters
        """
        params = {
            'keywords': [],
            'senders': [],
            'has_attachment': False,
            'is_unread': False
        }

        query_lower = query.lower()

        # Detect attachment requirement
        if any(word in query_lower for word in ['attachment', 'attached', 'file', 'document', 'pdf']):
            params['has_attachment'] = True

        # Detect unread requirement
        if 'unread' in query_lower:
            params['is_unread'] = True

        # Extract sender mentions (from/by pattern)
        sender_pattern = r'(?:from|by)\s+([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
        senders = re.findall(sender_pattern, query_lower)
        params['senders'] = senders

        # Extract quoted keywords
        quoted_keywords = re.findall(r'"([^"]+)"', query)
        params['keywords'].extend(quoted_keywords)

        # Extract common subject keywords (invoice, receipt, order, etc.)
        subject_keywords = [
            'invoice', 'receipt', 'order', 'payment', 'bill', 'statement',
            'confirmation', 'shipping', 'delivery', 'reminder', 'alert',
            'notification', 'report', 'summary', 'update'
        ]

        for keyword in subject_keywords:
            if keyword in query_lower and keyword not in params['keywords']:
                params['keywords'].append(keyword)

        return params

    def _build_gmail_query(self, params: Dict[str, Any]) -> str:
        """
        Build Gmail API query from extracted parameters.

        Args:
            params: Search parameters

        Returns:
            Gmail query string
        """
        return self.gmail_client.build_search_query(
            keywords=params['keywords'] if params['keywords'] else None,
            senders=params['senders'] if params['senders'] else None,
            has_attachment=params['has_attachment'],
            is_unread=params['is_unread']
        )

    def _filter_emails(
        self,
        emails: List[Dict[str, Any]],
        params: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Apply additional client-side filtering to emails.

        Args:
            emails: List of email dictionaries
            params: Search parameters

        Returns:
            Filtered email list
        """
        # Gmail API already does most filtering, but we can add
        # additional logic here if needed

        # For now, return as-is
        # Future: Add fuzzy matching, date range refinement, etc.

        return emails

    def _calculate_sender_stats(
        self,
        emails: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Calculate deterministic sender statistics.

        Args:
            emails: List of email dictionaries

        Returns:
            List of sender dictionaries with counts, sorted by frequency
        """
        # Extract sender email addresses
        senders = []
        for email in emails:
            sender = email.get('sender', '')
            # Parse email from "Name <email@example.com>" format
            email_match = re.search(r'<([^>]+)>', sender)
            if email_match:
                sender_email = email_match.group(1)
            else:
                # Use as-is if no angle brackets
                sender_email = sender.split()[0] if sender else 'Unknown'

            senders.append(sender_email)

        # Count occurrences
        sender_counts = Counter(senders)

        # Format as list of dicts, sorted by count descending
        sender_stats = [
            {'email': sender, 'count': count}
            for sender, count in sender_counts.most_common()
        ]

        return sender_stats

    def get_email_details(self, message_id: str) -> Optional[Dict[str, Any]]:
        """
        Get full details for a specific email.

        Args:
            message_id: Gmail message ID

        Returns:
            Email details or None if not found
        """
        try:
            return self.gmail_client.get_email(message_id, include_attachments=True)
        except Exception as e:
            logger.error(f"Failed to get email details: {str(e)}")
            return None


def extract_count_from_query(query: str) -> Optional[int]:
    """
    Extract explicit count requests from query.
    Used for validation and fallback.

    Args:
        query: Natural language query

    Returns:
        Expected count if explicitly mentioned, None otherwise
    """
    # Look for patterns like "how many", "count", etc.
    count_patterns = [
        r'how many',
        r'count',
        r'number of'
    ]

    for pattern in count_patterns:
        if re.search(pattern, query.lower()):
            # User is asking for a count - we should ensure we provide one
            return 0  # Sentinel value to indicate count is requested

    return None
