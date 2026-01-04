# Privacy Policy for Email Intelligence

**Last Updated:** January 4, 2026

## Overview

Email Intelligence ("we", "our", or "the App") is committed to protecting your privacy. This Privacy Policy explains how we collect, use, and safeguard your information when you use our AI-powered email analysis service.

## Information We Collect

### Google Account Information
- **Email address**: Used for authentication and identifying your account
- **OAuth authorization token**: Stored securely server-side to access your Gmail data

### Gmail Data (Read-Only Access)
When you use our service, we temporarily access:
- Email headers (sender, subject, date)
- Email body content
- Text-based attachments (PDF, DOCX, TXT)

**IMPORTANT:** We request ONLY the `gmail.readonly` scope. We cannot and will not:
- Send emails on your behalf
- Delete or modify your emails
- Access your contacts or calendar
- Share your emails with third parties

### Usage Data
- Query history metadata (timestamps, query counts)
- Processing performance metrics
- Error logs (anonymized)

## How We Use Your Data

### Processing Only
- Email content is processed **ephemerally** (in-memory only)
- NO permanent storage of email content or attachments
- Data is discarded immediately after generating your query results

### What We Store
We store ONLY:
- Session identifiers (encrypted)
- OAuth tokens (encrypted at rest using AWS KMS)
- Query metadata (timestamp, query count)

### What We Don't Store
- Raw email content
- Email attachments
- Email headers beyond processing time
- Personal identifiable information beyond email address

## Data Security

### Encryption
- All data encrypted in transit (HTTPS/TLS 1.3)
- Tokens encrypted at rest using AWS KMS
- Database encryption enabled (DynamoDB server-side encryption)

### Access Control
- Strict IAM policies (least privilege)
- No human access to raw email data
- Automated processing only

### Infrastructure
- Hosted on AWS (SOC 2, ISO 27001 compliant)
- Free Tier resources for cost efficiency
- CloudWatch monitoring and alerting

## Third-Party Services

### Google APIs
- Used for OAuth authentication and Gmail access
- Subject to [Google's Privacy Policy](https://policies.google.com/privacy)
- [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy)

### Anthropic (Claude AI)
- Email content sent for summarization (ephemeral)
- Subject to [Anthropic's Privacy Policy](https://www.anthropic.com/privacy)
- No data retention by Anthropic beyond processing

### AWS Services
- Lambda, DynamoDB, API Gateway, Secrets Manager
- Subject to [AWS Privacy Notice](https://aws.amazon.com/privacy/)
- Data residency: US East (Virginia) region

## Your Rights

### Access and Control
- **View session data**: Check active sessions in app settings
- **Revoke access**: Disconnect app from [Google Account Settings](https://myaccount.google.com/permissions)
- **Delete account**: Email privacy@example.com to request full deletion

### Data Portability
- Query results can be exported within the app
- Session metadata available on request

### Right to Be Forgotten
- Request account deletion: privacy@example.com
- All data deleted within 30 days
- OAuth tokens immediately revoked

## Data Retention

### Active Sessions
- Session tokens: Valid until logout or 90 days of inactivity
- Query metadata: Retained for 90 days

### Deleted Accounts
- All user data deleted within 30 days
- OAuth tokens revoked immediately
- Anonymized analytics retained (no PII)

## Children's Privacy

This service is NOT intended for users under 13 years of age. We do not knowingly collect data from children.

## Changes to This Policy

We may update this policy periodically. Changes will be posted with an updated "Last Updated" date. Continued use constitutes acceptance of changes.

## Compliance

### GDPR (European Users)
- Legal basis: Consent (OAuth authorization)
- Data controller: [Company Name]
- EU representative: [Contact if applicable]
- Right to erasure, portability, and objection honored

### CCPA (California Users)
- We do NOT sell your personal information
- Right to know, delete, and opt-out honored
- Contact: privacy@example.com

### Google OAuth Verification
This app complies with:
- [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy)
- Limited Use requirements
- Scope limitation (gmail.readonly only)

## Contact Us

**Privacy Inquiries:**
- Email: privacy@example.com
- Response time: Within 7 business days

**Security Issues:**
- Email: security@example.com
- PGP Key: [Link to public key]

**General Support:**
- Email: support@example.com

## Legal Entity

[Company Name]
[Address]
[City, State, ZIP]
[Country]

---

**By using Email Intelligence, you acknowledge that you have read and understood this Privacy Policy.**
