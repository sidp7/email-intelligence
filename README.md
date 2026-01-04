# AI Email Intelligence MVP

Production-grade Android application with secure AWS backend for querying and summarizing Gmail inbox using natural language.

## Architecture Overview

```
┌─────────────────┐
│  Android Client │ (Kotlin + Jetpack Compose)
│  - Google Sign-In│
│  - Chat UI      │
└────────┬────────┘
         │ HTTPS
         ▼
┌─────────────────────────────────────────┐
│  AWS API Gateway                        │
│  - Rate limiting                        │
│  - Request validation                   │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  AWS Lambda (Python 3.11)               │
│  ┌─────────────────────────────────┐   │
│  │ /auth/callback                  │   │
│  │ /query                          │   │
│  │ /health                         │   │
│  └─────────────────────────────────┘   │
└────┬──────────────┬─────────────────────┘
     │              │
     ▼              ▼
┌─────────┐   ┌──────────────┐
│DynamoDB │   │Gmail API     │
│- Tokens │   │- Read-only   │
│- Metadata│  │- Attachments│
└─────────┘   └──────────────┘
     │
     ▼
┌─────────────────┐
│AWS Secrets Mgr  │
│- OAuth secrets  │
│- LLM API keys   │
└─────────────────┘
```

## Security Model

### Token Management
- **Android client**: NEVER stores tokens
- **Backend only**: Encrypted token storage in DynamoDB
- **Secrets Manager**: OAuth client secrets, LLM API keys
- **Encryption**: At-rest encryption for all sensitive data

### OAuth Flow
1. Android initiates Google Sign-In
2. Receives authorization code
3. Sends code to backend `/auth/callback`
4. Backend exchanges code for tokens
5. Backend stores encrypted tokens server-side
6. Backend returns session identifier to client

### API Security
- Rate limiting (100 req/hour per user)
- Request validation and sanitization
- User isolation (strict partition key enforcement)
- Least-privilege IAM roles
- No CORS for production (mobile client only)

## Compliance

### Google OAuth Scopes
- `https://www.googleapis.com/auth/gmail.readonly` (ONLY)
- No modification permissions requested
- Explicit user consent required

### Data Handling
- **NO persistent storage** of raw email content
- **NO persistent storage** of attachments
- Ephemeral processing only
- Attachment size limit: 10MB
- Supported formats: PDF, DOCX, TXT

### Privacy
- Clear consent screens
- Privacy Policy provided (see [docs/PRIVACY.md](docs/PRIVACY.md))
- Terms of Service provided (see [docs/TERMS.md](docs/TERMS.md))
- No background sync
- User-initiated queries only

## Project Structure

```
email-intelligence-mvp/
├── backend/
│   ├── src/
│   │   ├── lambdas/           # Lambda handler functions
│   │   │   ├── auth_handler.py
│   │   │   ├── query_handler.py
│   │   │   └── health_handler.py
│   │   ├── core/              # Core business logic
│   │   │   ├── gmail_client.py
│   │   │   ├── attachment_parser.py
│   │   │   ├── query_processor.py
│   │   │   └── token_manager.py
│   │   ├── services/          # External service integrations
│   │   │   ├── llm_service.py
│   │   │   └── secrets_service.py
│   │   └── utils/             # Utilities
│   │       ├── security.py
│   │       ├── validators.py
│   │       └── response.py
│   ├── tests/
│   ├── infrastructure/        # IaC (CloudFormation/CDK)
│   ├── requirements.txt
│   └── README.md
├── android/
│   └── EmailIntelligence/     # Android Studio project
│       ├── app/
│       │   └── src/main/
│       │       ├── java/com/email/intelligence/
│       │       │   ├── ui/
│       │       │   ├── data/
│       │       │   ├── network/
│       │       │   └── auth/
│       │       └── res/
│       └── build.gradle.kts
├── docs/
│   ├── PRIVACY.md
│   ├── TERMS.md
│   ├── SETUP.md
│   └── API.md
└── README.md
```

## Prerequisites

### AWS
- AWS account with Free Tier eligibility
- AWS CLI configured (`aws configure`)
- IAM permissions for:
  - Lambda
  - API Gateway
  - DynamoDB
  - Secrets Manager
  - CloudWatch Logs

### Google Cloud
- Google Cloud project
- OAuth 2.0 credentials configured
- Gmail API enabled

### Development Tools
- Python 3.11+
- Node.js 18+ (for AWS CDK)
- Android Studio Hedgehog or later
- JDK 17

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Install dependencies
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure secrets
aws secretsmanager create-secret \
  --name email-intelligence/oauth \
  --secret-string '{
    "client_id": "YOUR_GOOGLE_CLIENT_ID",
    "client_secret": "YOUR_GOOGLE_CLIENT_SECRET",
    "redirect_uri": "https://your-api-gateway-url/auth/callback"
  }'

aws secretsmanager create-secret \
  --name email-intelligence/llm \
  --secret-string '{
    "provider": "anthropic",
    "api_key": "YOUR_ANTHROPIC_API_KEY"
  }'

# Deploy infrastructure
cd infrastructure
npm install
npx cdk bootstrap
npx cdk deploy
```

### 2. Android Setup

```bash
cd android/EmailIntelligence

# Update local.properties with API endpoint
echo "API_BASE_URL=https://your-api-gateway-url" >> local.properties

# Open in Android Studio
# Sync Gradle
# Run on device or emulator
```

### 3. OAuth Configuration

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create OAuth 2.0 Client ID (Android)
3. Add SHA-1 fingerprint:
   ```bash
   keytool -list -v -keystore ~/.android/debug.keystore -alias androiddebugkey -storepass android -keypass android
   ```
4. Configure OAuth consent screen
5. Add test users for development
6. Submit for verification before production

## Local Development

### Backend Testing
```bash
cd backend
pytest tests/ -v --cov=src
```

### Lambda Local Invocation
```bash
sam local start-api
```

### Android Testing
```bash
./gradlew test
./gradlew connectedAndroidTest
```

## API Endpoints

### POST /auth/callback
Exchange OAuth code for session.

**Request:**
```json
{
  "code": "4/0AbcDef...",
  "platform": "android"
}
```

**Response:**
```json
{
  "session_id": "uuid-v4",
  "user_email": "user@example.com",
  "expires_at": 1234567890
}
```

### POST /query
Process natural language email query.

**Request:**
```json
{
  "session_id": "uuid-v4",
  "query": "How many emails about invoices did I get last month?",
  "time_range_days": 30
}
```

**Response:**
```json
{
  "summary": "You received 12 emails about invoices last month.",
  "count": 12,
  "senders": [
    {"email": "billing@vendor.com", "count": 8},
    {"email": "invoices@supplier.com", "count": 4}
  ],
  "highlights": [
    "8 invoices from billing@vendor.com totaling $12,450",
    "4 invoices from supplier requiring payment by end of month"
  ],
  "processing_time_ms": 2340
}
```

### GET /health
Health check endpoint.

## Configuration

### Environment Variables (Lambda)

```bash
ENVIRONMENT=production
DYNAMODB_TABLE=email-intelligence-users
TOKEN_ENCRYPTION_KEY_ID=alias/email-intelligence
MAX_ATTACHMENT_SIZE_MB=10
QUERY_TIME_LIMIT_DAYS=60
RATE_LIMIT_PER_HOUR=100
```

### Android Build Config

```kotlin
// build.gradle.kts
android {
    buildTypes {
        release {
            buildConfigField("String", "API_BASE_URL", "\"https://api.example.com\"")
        }
        debug {
            buildConfigField("String", "API_BASE_URL", "\"https://dev.api.example.com\"")
        }
    }
}
```

## Monitoring & Logging

### CloudWatch Metrics
- Lambda invocation count
- API Gateway 4xx/5xx errors
- DynamoDB read/write capacity
- Attachment processing failures

### Structured Logging
All Lambda functions use structured JSON logging:
```json
{
  "timestamp": "2025-01-04T10:30:00Z",
  "level": "INFO",
  "user_id": "hashed-user-id",
  "action": "query_processed",
  "duration_ms": 1234,
  "email_count": 45
}
```

## Cost Estimation (AWS Free Tier)

### Monthly Usage (1000 active users)
- **API Gateway**: 1M requests = $3.50
- **Lambda**: 400,000 GB-seconds = FREE (within tier)
- **DynamoDB**: 25 GB storage + 200M requests = FREE (within tier)
- **Secrets Manager**: 2 secrets = $0.80
- **Data Transfer**: Minimal (< $1)

**Total**: ~$5-10/month

### Scaling Considerations
- Free tier exhaustion at ~5,000 active users
- DynamoDB on-demand pricing recommended
- Lambda concurrency limits (1000 default)

## Security Checklist

- [ ] OAuth client secrets in Secrets Manager
- [ ] LLM API keys in Secrets Manager
- [ ] DynamoDB encryption at rest enabled
- [ ] Lambda environment variables encrypted
- [ ] API Gateway rate limiting configured
- [ ] CloudWatch Logs retention set (7 days)
- [ ] IAM roles follow least privilege
- [ ] No hardcoded credentials in code
- [ ] Android ProGuard rules configured
- [ ] HTTPS only (no HTTP fallback)

## Production Readiness Checklist

### Google OAuth Verification
- [ ] Privacy Policy published at public URL
- [ ] Terms of Service published at public URL
- [ ] OAuth consent screen configured
- [ ] Scopes limited to gmail.readonly
- [ ] Screen recording prepared showing:
  - [ ] OAuth flow
  - [ ] Scope consent
  - [ ] Data usage
  - [ ] Data deletion

### Google Play Store
- [ ] App signed with production keystore
- [ ] Privacy Policy linked in listing
- [ ] Data Safety form completed
- [ ] Permissions justified:
  - [ ] INTERNET (API communication)
  - [ ] GET_ACCOUNTS (Google Sign-In)

### AWS Production
- [ ] Multi-AZ deployment
- [ ] CloudWatch alarms configured
- [ ] Backup strategy for DynamoDB
- [ ] Disaster recovery plan documented
- [ ] Security group rules audited

## Known Limitations (MVP)

1. **Single inbox only**: No multi-account support
2. **Read-only**: No email actions (delete, archive, reply)
3. **Time-bounded**: Queries limited to last 60 days
4. **Attachment types**: PDF, DOCX, TXT only
5. **Attachment size**: 10MB maximum
6. **Rate limits**: 100 queries/hour per user
7. **No offline mode**: Requires network connectivity

## Roadmap (V2+)

### Phase 2: Enhanced Functionality
- [ ] Email actions (archive, delete, reply)
- [ ] Multi-inbox support (personal + work)
- [ ] Extended attachment support (Excel, images with OCR)
- [ ] Saved queries and alerts
- [ ] Export summaries to PDF

### Phase 3: Platform Expansion
- [ ] iOS app (SwiftUI)
- [ ] Web app (React)
- [ ] Chrome extension
- [ ] API for third-party integrations

### Phase 4: Advanced Features
- [ ] Email categorization and auto-tagging
- [ ] Sentiment analysis
- [ ] Predictive responses
- [ ] Smart scheduling from emails
- [ ] Team/workspace features

### Phase 5: Monetization
- [ ] Free tier: 50 queries/month
- [ ] Pro tier: Unlimited queries, priority processing
- [ ] Enterprise: Multi-user, SSO, audit logs

## Troubleshooting

### "Invalid OAuth code" error
- Check redirect URI matches exactly in Google Console
- Ensure code is used within 60 seconds
- Verify client ID matches Android app

### "Insufficient permissions" error
- Confirm gmail.readonly scope granted
- Re-authenticate user
- Check token expiration

### Slow query responses
- Reduce time range (e.g., 7 days instead of 30)
- Check Gmail API quota limits
- Monitor Lambda execution time
- Consider pagination for large result sets

### Attachment parsing failures
- Verify MIME type detection
- Check file size limits
- Review CloudWatch logs for detailed errors
- Ensure Python dependencies installed (pdfplumber, python-docx)

## Support & Contributing

### Reporting Issues
- Check existing GitHub issues
- Provide detailed reproduction steps
- Include relevant logs (redact sensitive data)

### Contributing
- Fork repository
- Create feature branch
- Write tests for new functionality
- Ensure all tests pass
- Submit pull request with clear description

## License

MIT License - See [LICENSE](LICENSE) file

## Compliance & Legal

- **GDPR**: Users can request data deletion via support
- **CCPA**: California users have data rights
- **Google API ToS**: Full compliance required
- **AWS Acceptable Use**: No prohibited content processing

## Contact

- Technical Support: support@example.com
- Privacy Inquiries: privacy@example.com
- Security Issues: security@example.com (PGP key available)

---

**Built with**: AWS Lambda • DynamoDB • API Gateway • Android • Kotlin • Jetpack Compose • Gmail API • Claude AI
