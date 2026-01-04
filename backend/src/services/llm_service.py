"""
LLM service abstraction for email summarization and analysis.
Supports multiple providers with standardized interface.
"""
from typing import Dict, List, Any, Protocol
from abc import ABC, abstractmethod
import logging
import anthropic

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def summarize_emails(
        self,
        emails: List[Dict[str, Any]],
        query: str,
        max_tokens: int = 1000
    ) -> str:
        """
        Generate a summary of emails based on user query.

        Args:
            emails: List of email dictionaries with subject, sender, body, etc.
            query: User's natural language query
            max_tokens: Maximum tokens for response

        Returns:
            Summarized text
        """
        pass

    @abstractmethod
    def extract_highlights(
        self,
        emails: List[Dict[str, Any]],
        query: str,
        max_highlights: int = 5
    ) -> List[str]:
        """
        Extract key highlights from emails relevant to query.

        Args:
            emails: List of email dictionaries
            query: User's natural language query
            max_highlights: Maximum number of highlights

        Returns:
            List of highlight strings
        """
        pass


class AnthropicProvider(LLMProvider):
    """Anthropic Claude implementation."""

    def __init__(self, api_key: str, model: str = 'claude-3-5-sonnet-20241022'):
        """
        Initialize Anthropic client.

        Args:
            api_key: Anthropic API key
            model: Model identifier
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def summarize_emails(
        self,
        emails: List[Dict[str, Any]],
        query: str,
        max_tokens: int = 1000
    ) -> str:
        """Generate email summary using Claude."""
        try:
            # Prepare email context
            email_context = self._format_emails_for_context(emails)

            prompt = f"""You are analyzing emails to answer a user's query.

User Query: {query}

Emails to analyze ({len(emails)} total):
{email_context}

Instructions:
1. Answer the user's query accurately based ONLY on the provided emails
2. Be specific and cite sender names when relevant
3. If the query asks for counts, use the exact count provided in the metadata
4. Keep the summary concise (2-3 sentences max)
5. Do not make assumptions or add information not present in the emails

Summary:"""

            message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=0.3,  # Lower temperature for factual accuracy
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            return message.content[0].text.strip()

        except Exception as e:
            logger.error(f"Anthropic summarization failed: {str(e)}")
            raise Exception("Failed to generate email summary")

    def extract_highlights(
        self,
        emails: List[Dict[str, Any]],
        query: str,
        max_highlights: int = 5
    ) -> List[str]:
        """Extract key highlights using Claude."""
        try:
            email_context = self._format_emails_for_context(emails)

            prompt = f"""Extract {max_highlights} key highlights from these emails relevant to the user's query.

User Query: {query}

Emails:
{email_context}

Instructions:
1. Extract factual highlights that directly answer or relate to the query
2. Each highlight should be a single, concise bullet point
3. Include specific details (sender names, dates, amounts, etc.) when relevant
4. Return ONLY the highlights as a numbered list
5. Do not add commentary or explanations

Highlights:"""

            message = self.client.messages.create(
                model=self.model,
                max_tokens=500,
                temperature=0.3,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            # Parse numbered list into array
            response_text = message.content[0].text.strip()
            highlights = []

            for line in response_text.split('\n'):
                line = line.strip()
                # Remove numbering (1., 2., etc. or bullet points)
                if line and len(highlights) < max_highlights:
                    # Remove leading numbers, dots, dashes, asterisks
                    cleaned = line.lstrip('0123456789.-*• ').strip()
                    if cleaned:
                        highlights.append(cleaned)

            return highlights[:max_highlights]

        except Exception as e:
            logger.error(f"Anthropic highlight extraction failed: {str(e)}")
            # Return empty list on failure - highlights are optional
            return []

    def _format_emails_for_context(self, emails: List[Dict[str, Any]]) -> str:
        """
        Format emails for LLM context window.

        Args:
            emails: List of email dictionaries

        Returns:
            Formatted string
        """
        formatted = []

        for idx, email in enumerate(emails, 1):
            sender = email.get('sender', 'Unknown')
            subject = email.get('subject', 'No subject')
            date = email.get('date', 'Unknown date')
            snippet = email.get('snippet', '')
            body = email.get('body', '')

            # Limit body length to prevent token overflow
            body_preview = body[:500] if body else snippet[:200]

            formatted.append(
                f"--- Email {idx} ---\n"
                f"From: {sender}\n"
                f"Date: {date}\n"
                f"Subject: {subject}\n"
                f"Content: {body_preview}\n"
            )

        return '\n'.join(formatted)


class OpenAIProvider(LLMProvider):
    """
    OpenAI implementation (placeholder for future support).
    Not implemented in MVP.
    """

    def __init__(self, api_key: str, model: str = 'gpt-4-turbo-preview'):
        raise NotImplementedError("OpenAI provider not implemented in MVP")

    def summarize_emails(
        self,
        emails: List[Dict[str, Any]],
        query: str,
        max_tokens: int = 1000
    ) -> str:
        raise NotImplementedError("OpenAI provider not implemented in MVP")

    def extract_highlights(
        self,
        emails: List[Dict[str, Any]],
        query: str,
        max_highlights: int = 5
    ) -> List[str]:
        raise NotImplementedError("OpenAI provider not implemented in MVP")


class LLMService:
    """
    High-level LLM service with provider abstraction.
    """

    def __init__(self, provider: str, api_key: str, model: str = None):
        """
        Initialize LLM service with specified provider.

        Args:
            provider: Provider name ('anthropic', 'openai')
            api_key: API key for the provider
            model: Optional model override

        Raises:
            ValueError: If provider is not supported
        """
        self.provider_name = provider.lower()

        if self.provider_name == 'anthropic':
            self.provider = AnthropicProvider(
                api_key=api_key,
                model=model or 'claude-3-5-sonnet-20241022'
            )
        elif self.provider_name == 'openai':
            self.provider = OpenAIProvider(
                api_key=api_key,
                model=model or 'gpt-4-turbo-preview'
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")

        logger.info(f"Initialized LLM service with provider: {self.provider_name}")

    def process_query(
        self,
        emails: List[Dict[str, Any]],
        query: str,
        deterministic_count: int,
        deterministic_senders: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Process user query with LLM enhancement.

        Args:
            emails: List of relevant emails
            query: User's natural language query
            deterministic_count: Pre-calculated exact count
            deterministic_senders: Pre-calculated sender statistics

        Returns:
            Dictionary with summary, highlights, and metadata
        """
        try:
            # Generate summary
            summary = self.provider.summarize_emails(
                emails=emails,
                query=query,
                max_tokens=1000
            )

            # Extract highlights
            highlights = self.provider.extract_highlights(
                emails=emails,
                query=query,
                max_highlights=5
            )

            return {
                'summary': summary,
                'highlights': highlights,
                'count': deterministic_count,  # Always use deterministic count
                'senders': deterministic_senders,  # Always use deterministic senders
                'llm_provider': self.provider_name
            }

        except Exception as e:
            logger.error(f"LLM processing failed: {str(e)}")
            # Fallback to deterministic data only
            return {
                'summary': f"Found {deterministic_count} emails matching your query.",
                'highlights': [],
                'count': deterministic_count,
                'senders': deterministic_senders,
                'llm_provider': 'fallback'
            }
