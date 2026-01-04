"""
Gmail API client for read-only email access with attachment support.
"""
import base64
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
import logging

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .attachment_parser import AttachmentParser

logger = logging.getLogger(__name__)


class GmailClient:
    """
    Gmail API client with read-only access.
    Handles email fetching, parsing, and attachment processing.
    """

    def __init__(self, access_token: str):
        """
        Initialize Gmail API client.

        Args:
            access_token: OAuth 2.0 access token
        """
        credentials = Credentials(token=access_token)
        self.service = build('gmail', 'v1', credentials=credentials)
        self.attachment_parser = AttachmentParser()

    def get_user_email(self) -> str:
        """
        Get authenticated user's email address.

        Returns:
            User email address

        Raises:
            Exception: If API call fails
        """
        try:
            profile = self.service.users().getProfile(userId='me').execute()
            return profile['emailAddress']

        except HttpError as e:
            logger.error(f"Failed to get user profile: {str(e)}")
            raise Exception("Failed to retrieve user email address")

    def search_emails(
        self,
        query: str,
        max_results: int = 100,
        time_range_days: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Search emails using Gmail query syntax.

        Args:
            query: Gmail search query
            max_results: Maximum emails to return (default 100, max 500)
            time_range_days: Limit to emails from last N days

        Returns:
            List of email dictionaries with metadata and content

        Raises:
            Exception: If search fails
        """
        try:
            # Build query with time range if specified
            search_query = query
            if time_range_days:
                cutoff_date = datetime.utcnow() - timedelta(days=time_range_days)
                date_str = cutoff_date.strftime('%Y/%m/%d')
                search_query = f"{query} after:{date_str}"

            logger.info(f"Searching emails with query: {search_query}")

            # Search for messages
            messages = []
            page_token = None
            max_results = min(max_results, 500)  # Hard cap at 500

            while len(messages) < max_results:
                results = self.service.users().messages().list(
                    userId='me',
                    q=search_query,
                    maxResults=min(100, max_results - len(messages)),
                    pageToken=page_token
                ).execute()

                if 'messages' not in results:
                    break

                messages.extend(results['messages'])

                page_token = results.get('nextPageToken')
                if not page_token:
                    break

            logger.info(f"Found {len(messages)} messages")

            # Fetch full details for each message
            emails = []
            for msg in messages:
                try:
                    email_data = self.get_email(msg['id'])
                    if email_data:
                        emails.append(email_data)
                except Exception as e:
                    logger.warning(f"Failed to fetch email {msg['id']}: {str(e)}")
                    continue

            return emails

        except HttpError as e:
            logger.error(f"Gmail search failed: {str(e)}")
            raise Exception("Failed to search emails")

    def get_email(self, message_id: str, include_attachments: bool = True) -> Optional[Dict[str, Any]]:
        """
        Fetch full email details including body and attachments.

        Args:
            message_id: Gmail message ID
            include_attachments: Whether to download and parse attachments

        Returns:
            Email dictionary with all details or None if fetch fails
        """
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()

            # Extract headers
            headers = {h['name']: h['value'] for h in message['payload']['headers']}

            sender = headers.get('From', 'Unknown')
            subject = headers.get('Subject', 'No subject')
            date_str = headers.get('Date', '')

            # Parse date
            try:
                date = parsedate_to_datetime(date_str).isoformat() if date_str else None
            except Exception:
                date = None

            # Extract body
            body = self._extract_body(message['payload'])

            # Get snippet
            snippet = message.get('snippet', '')

            # Extract attachments if requested
            attachment_texts = []
            if include_attachments:
                attachments = self._extract_attachments(message['payload'])
                for attachment in attachments:
                    try:
                        att_data = self._download_attachment(
                            message_id,
                            attachment['attachment_id']
                        )
                        if att_data:
                            text = self.attachment_parser.parse_attachment(
                                content=att_data,
                                filename=attachment['filename'],
                                mime_type=attachment['mime_type']
                            )
                            if text:
                                attachment_texts.append({
                                    'filename': attachment['filename'],
                                    'text': text
                                })
                    except Exception as e:
                        logger.warning(
                            f"Failed to parse attachment {attachment['filename']}: {str(e)}"
                        )
                        continue

            return {
                'id': message_id,
                'sender': sender,
                'subject': subject,
                'date': date,
                'snippet': snippet,
                'body': body,
                'attachments': attachment_texts,
                'labels': message.get('labelIds', [])
            }

        except HttpError as e:
            logger.error(f"Failed to fetch email {message_id}: {str(e)}")
            return None

    def _extract_body(self, payload: Dict[str, Any]) -> str:
        """
        Extract email body text from message payload.

        Args:
            payload: Gmail message payload

        Returns:
            Extracted body text
        """
        body_parts = []

        # Check for direct body
        if 'body' in payload and 'data' in payload['body']:
            body_data = payload['body']['data']
            decoded = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
            body_parts.append(decoded)

        # Check for multipart
        if 'parts' in payload:
            for part in payload['parts']:
                mime_type = part.get('mimeType', '')

                # Prefer plain text, accept HTML as fallback
                if mime_type == 'text/plain' or mime_type == 'text/html':
                    if 'body' in part and 'data' in part['body']:
                        body_data = part['body']['data']
                        decoded = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
                        body_parts.append(decoded)

                # Recursively handle nested parts
                elif 'parts' in part:
                    nested_body = self._extract_body(part)
                    if nested_body:
                        body_parts.append(nested_body)

        return '\n\n'.join(body_parts)

    def _extract_attachments(self, payload: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        Extract attachment metadata from message payload.

        Args:
            payload: Gmail message payload

        Returns:
            List of attachment info dictionaries
        """
        attachments = []

        if 'parts' in payload:
            for part in payload['parts']:
                # Check if part is an attachment
                if 'filename' in part and part['filename']:
                    filename = part['filename']
                    mime_type = part.get('mimeType', 'application/octet-stream')

                    # Only process supported types
                    supported_types = {
                        'application/pdf',
                        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                        'application/msword',
                        'text/plain',
                        'text/html',
                        'text/csv'
                    }

                    if mime_type in supported_types:
                        if 'body' in part and 'attachmentId' in part['body']:
                            attachments.append({
                                'filename': filename,
                                'mime_type': mime_type,
                                'attachment_id': part['body']['attachmentId'],
                                'size': part['body'].get('size', 0)
                            })

                # Recursively check nested parts
                if 'parts' in part:
                    nested_attachments = self._extract_attachments(part)
                    attachments.extend(nested_attachments)

        return attachments

    def _download_attachment(
        self,
        message_id: str,
        attachment_id: str
    ) -> Optional[bytes]:
        """
        Download attachment data from Gmail.

        Args:
            message_id: Message ID
            attachment_id: Attachment ID

        Returns:
            Attachment bytes or None if download fails
        """
        try:
            attachment = self.service.users().messages().attachments().get(
                userId='me',
                messageId=message_id,
                id=attachment_id
            ).execute()

            if 'data' in attachment:
                return base64.urlsafe_b64decode(attachment['data'])

            return None

        except HttpError as e:
            logger.error(f"Failed to download attachment {attachment_id}: {str(e)}")
            return None

    def build_search_query(
        self,
        keywords: Optional[List[str]] = None,
        senders: Optional[List[str]] = None,
        has_attachment: bool = False,
        is_unread: bool = False
    ) -> str:
        """
        Build Gmail search query from parameters.

        Args:
            keywords: Keywords to search for
            senders: Sender email addresses
            has_attachment: Only emails with attachments
            is_unread: Only unread emails

        Returns:
            Gmail query string
        """
        query_parts = []

        if keywords:
            keyword_query = ' OR '.join(f'"{kw}"' for kw in keywords)
            query_parts.append(f'({keyword_query})')

        if senders:
            sender_query = ' OR '.join(f'from:{sender}' for sender in senders)
            query_parts.append(f'({sender_query})')

        if has_attachment:
            query_parts.append('has:attachment')

        if is_unread:
            query_parts.append('is:unread')

        return ' '.join(query_parts) if query_parts else ''
