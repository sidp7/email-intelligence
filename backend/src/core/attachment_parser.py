"""
Secure attachment parsing for PDF, DOCX, and text files.
All processing is ephemeral - no persistent storage.
"""
import io
import logging
from typing import Optional, Dict
import tempfile
import os

# Import with error handling for optional dependencies
try:
    import pdfplumber
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logging.warning("pdfplumber not available - PDF parsing disabled")

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logging.warning("python-docx not available - DOCX parsing disabled")

from ..utils.validators import validate_mime_type, validate_attachment_size, sanitize_filename

logger = logging.getLogger(__name__)


class AttachmentParser:
    """
    Securely parse text from email attachments.
    Sandboxed processing with size limits and type validation.
    """

    def __init__(self, max_size_mb: int = 10, max_text_length: int = 50000):
        """
        Initialize attachment parser.

        Args:
            max_size_mb: Maximum attachment size in MB (default 10)
            max_text_length: Maximum extracted text length (default 50k chars)
        """
        self.max_size_mb = max_size_mb
        self.max_text_length = max_text_length

    def parse_attachment(
        self,
        content: bytes,
        filename: str,
        mime_type: str
    ) -> Optional[str]:
        """
        Parse text content from attachment.

        Args:
            content: Raw attachment bytes
            filename: Original filename
            mime_type: MIME type of attachment

        Returns:
            Extracted text or None if parsing fails

        Raises:
            ValueError: If validation fails
        """
        # Validate inputs
        sanitized_filename = sanitize_filename(filename)
        validated_mime = validate_mime_type(mime_type)
        validate_attachment_size(len(content), self.max_size_mb)

        logger.info(
            f"Parsing attachment: {sanitized_filename} "
            f"({len(content)} bytes, {validated_mime})"
        )

        try:
            # Route to appropriate parser
            if validated_mime == 'application/pdf':
                text = self._parse_pdf(content)

            elif validated_mime in [
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                'application/msword'
            ]:
                text = self._parse_docx(content)

            elif validated_mime in ['text/plain', 'text/html', 'text/csv']:
                text = self._parse_text(content)

            else:
                logger.warning(f"Unsupported MIME type: {validated_mime}")
                return None

            # Enforce maximum text length
            if text and len(text) > self.max_text_length:
                logger.warning(
                    f"Truncating extracted text from {len(text)} to {self.max_text_length} chars"
                )
                text = text[:self.max_text_length]

            return text

        except Exception as e:
            logger.error(f"Failed to parse attachment {sanitized_filename}: {str(e)}")
            return None

    def _parse_pdf(self, content: bytes) -> Optional[str]:
        """
        Extract text from PDF using pdfplumber.

        Args:
            content: PDF file bytes

        Returns:
            Extracted text or None
        """
        if not PDF_AVAILABLE:
            logger.error("PDF parsing not available - pdfplumber not installed")
            return None

        try:
            # Use in-memory file to avoid disk writes
            with io.BytesIO(content) as pdf_file:
                with pdfplumber.open(pdf_file) as pdf:
                    text_parts = []

                    # Limit pages to prevent excessive processing
                    max_pages = 100
                    page_count = min(len(pdf.pages), max_pages)

                    for page_num, page in enumerate(pdf.pages[:page_count], 1):
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)

                        # Early exit if we've exceeded max text length
                        total_length = sum(len(p) for p in text_parts)
                        if total_length > self.max_text_length:
                            logger.info(f"Stopping PDF parse at page {page_num} - max length reached")
                            break

                    if len(pdf.pages) > max_pages:
                        logger.warning(f"PDF has {len(pdf.pages)} pages - only processed first {max_pages}")

                    return '\n\n'.join(text_parts)

        except Exception as e:
            logger.error(f"PDF parsing error: {str(e)}")
            return None

    def _parse_docx(self, content: bytes) -> Optional[str]:
        """
        Extract text from DOCX using python-docx.

        Args:
            content: DOCX file bytes

        Returns:
            Extracted text or None
        """
        if not DOCX_AVAILABLE:
            logger.error("DOCX parsing not available - python-docx not installed")
            return None

        try:
            # Use in-memory file
            with io.BytesIO(content) as docx_file:
                document = Document(docx_file)
                text_parts = []

                # Extract paragraphs
                for paragraph in document.paragraphs:
                    if paragraph.text.strip():
                        text_parts.append(paragraph.text)

                    # Early exit if exceeding max length
                    total_length = sum(len(p) for p in text_parts)
                    if total_length > self.max_text_length:
                        logger.info("Stopping DOCX parse - max length reached")
                        break

                # Extract tables
                for table in document.tables:
                    for row in table.rows:
                        row_text = ' | '.join(cell.text.strip() for cell in row.cells)
                        if row_text:
                            text_parts.append(row_text)

                    # Check length again
                    total_length = sum(len(p) for p in text_parts)
                    if total_length > self.max_text_length:
                        break

                return '\n\n'.join(text_parts)

        except Exception as e:
            logger.error(f"DOCX parsing error: {str(e)}")
            return None

    def _parse_text(self, content: bytes) -> Optional[str]:
        """
        Parse plain text files.

        Args:
            content: Text file bytes

        Returns:
            Decoded text or None
        """
        try:
            # Try UTF-8 first
            try:
                text = content.decode('utf-8')
            except UnicodeDecodeError:
                # Fallback to latin-1 which accepts all byte values
                logger.warning("UTF-8 decode failed, falling back to latin-1")
                text = content.decode('latin-1')

            return text.strip()

        except Exception as e:
            logger.error(f"Text parsing error: {str(e)}")
            return None


def parse_attachment_safe(
    content: bytes,
    filename: str,
    mime_type: str,
    max_size_mb: int = 10
) -> Dict[str, any]:
    """
    Convenience function for safe attachment parsing with error handling.

    Args:
        content: Attachment bytes
        filename: Original filename
        mime_type: MIME type
        max_size_mb: Maximum size limit

    Returns:
        Dictionary with success status and extracted text or error
    """
    try:
        parser = AttachmentParser(max_size_mb=max_size_mb)
        text = parser.parse_attachment(content, filename, mime_type)

        if text:
            return {
                'success': True,
                'text': text,
                'length': len(text)
            }
        else:
            return {
                'success': False,
                'error': 'Failed to extract text from attachment'
            }

    except ValueError as e:
        return {
            'success': False,
            'error': str(e)
        }
    except Exception as e:
        logger.error(f"Unexpected error in attachment parsing: {str(e)}")
        return {
            'success': False,
            'error': 'Internal error processing attachment'
        }
