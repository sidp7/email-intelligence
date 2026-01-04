# Email Intelligence Backend

Production-grade Python backend for Email Intelligence MVP, deployed on AWS Lambda.

## Architecture

```
┌─────────────────────┐
│   API Gateway       │
│   (REST API)        │
└──────────┬──────────┘
           │
    ┌──────┴──────┬─────────────┬────────────┐
    │             │             │            │
┌───▼───┐   ┌────▼────┐   ┌───▼─────┐      │
│ Auth  │   │ Query   │   │ Health  │      │
│Lambda │   │ Lambda  │   │ Lambda  │      │
└───┬───┘   └────┬────┘   └─────────┘      │
    │            │                          │
    └────────┬───┴──────────────────────────┘
             │
    ┌────────▼────────┐
    │   DynamoDB      │
    │ (User Tokens)   │
    └─────────────────┘
             │
    ┌────────▼────────┐
    │ Secrets Manager │
    │ (OAuth, LLM)    │
    └─────────────────┘
```

## Directory Structure

```
backend/
├── src/
│   ├── lambdas/              # Lambda handler functions
│   │   ├── auth_handler.py   # OAuth token exchange
│   │   ├── query_handler.py  # Email query processing
│   │   └── health_handler.py # Health check
│   ├── core/                 # Core business logic
│   │   ├── gmail_client.py   # Gmail API integration
│   │   ├── attachment_parser.py # PDF/DOCX parsing
│   │   ├── query_processor.py   # Query orchestration
│   │   └── token_manager.py     # Token storage/retrieval
│   ├── services/             # External integrations
│   │   ├── llm_service.py    # LLM abstraction (Anthropic)
│   │   └── secrets_service.py # AWS Secrets Manager
│   └── utils/                # Utilities
│       ├── security.py       # Encryption, hashing
│       ├── validators.py     # Input validation
│       └── response.py       # API response formatting
├── tests/                    # Unit and integration tests
├── infrastructure/           # CloudFormation templates
├── requirements.txt          # Python dependencies
└── README.md
```

## Key Features

### Security
- ✅ OAuth 2.0 authorization code flow
- ✅ Server-side token storage only (never client-side)
- ✅ AWS KMS encryption for tokens
- ✅ Request validation and sanitization
- ✅ Rate limiting (100 req/hour per user)
- ✅ Structured logging with PII redaction

### Gmail Integration
- ✅ Read-only access (gmail.readonly scope)
- ✅ Email header, body, and snippet retrieval
- ✅ Attachment parsing (PDF, DOCX, TXT)
- ✅ Ephemeral processing (no persistent storage)
- ✅ Size limits enforced (10MB per attachment)

### LLM Integration
- ✅ Provider abstraction (Anthropic Claude)
- ✅ Deterministic counts (not LLM-dependent)
- ✅ Fallback on LLM failure
- ✅ Configurable models via Secrets Manager

## Setup

### Prerequisites

```bash
# Python 3.11+
python --version

# AWS CLI configured
aws configure list

# Virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Environment Variables

```bash
export DYNAMODB_TABLE="email-intelligence-users-production"
export KMS_KEY_ID="alias/email-intelligence"
export AWS_REGION="us-east-1"
export RATE_LIMIT_PER_HOUR="100"
export MAX_QUERY_TIME_DAYS="60"
```

### Configure Secrets

See [SETUP.md](../docs/SETUP.md#22-create-secrets-in-aws-secrets-manager) for detailed instructions.

## Development

### Running Tests

```bash
# Unit tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=src --cov-report=html

# Specific test file
pytest tests/test_gmail_client.py -v
```

### Local Testing with SAM

```bash
# Install AWS SAM CLI
pip install aws-sam-cli

# Start local API
sam local start-api --template infrastructure/cloudformation-template.yaml

# Test endpoint
curl -X GET http://localhost:3000/health
```

### Code Quality

```bash
# Type checking
mypy src/

# Linting
flake8 src/ --max-line-length=100

# Formatting
black src/
```

## Deployment

### Package Lambda Code

```bash
# Clean build directory
rm -rf build/
mkdir build/

# Install dependencies
pip install -r requirements.txt -t build/

# Copy source code
cp -r src/* build/

# Create ZIP
cd build
zip -r ../lambda-deployment.zip .
cd ..
```

### Deploy with CloudFormation

```bash
# Create stack
aws cloudformation create-stack \
  --stack-name email-intelligence-prod \
  --template-body file://infrastructure/cloudformation-template.yaml \
  --parameters ParameterKey=Environment,ParameterValue=production \
  --capabilities CAPABILITY_NAMED_IAM

# Update stack
aws cloudformation update-stack \
  --stack-name email-intelligence-prod \
  --template-body file://infrastructure/cloudformation-template.yaml \
  --parameters ParameterKey=Environment,ParameterValue=production \
  --capabilities CAPABILITY_NAMED_IAM
```

### Update Lambda Functions

```bash
# Upload to S3
aws s3 cp lambda-deployment.zip s3://email-intelligence-lambda-code/

# Update function code
aws lambda update-function-code \
  --function-name email-intelligence-query-production \
  --s3-bucket email-intelligence-lambda-code \
  --s3-key lambda-deployment.zip
```

## Monitoring

### CloudWatch Logs

```bash
# Tail logs
aws logs tail /aws/lambda/email-intelligence-query-production --follow

# Filter errors
aws logs filter-log-events \
  --log-group-name /aws/lambda/email-intelligence-query-production \
  --filter-pattern "ERROR"
```

### Metrics

Key CloudWatch metrics to monitor:
- `Invocations` - Total Lambda invocations
- `Errors` - Function errors
- `Duration` - Execution time
- `Throttles` - Rate limiting events
- `ConcurrentExecutions` - Parallel executions

### Alarms

```bash
# Create alarm for errors
aws cloudwatch put-metric-alarm \
  --alarm-name email-intelligence-query-errors \
  --alarm-description "Alert on Lambda errors" \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --period 300 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold
```

## API Reference

See [API.md](../docs/API.md) for complete API documentation.

### Quick Examples

#### Health Check
```bash
curl -X GET https://api.example.com/health
```

#### Authenticate
```bash
curl -X POST https://api.example.com/auth/callback \
  -H "Content-Type: application/json" \
  -d '{"code":"AUTH_CODE","platform":"android"}'
```

#### Query Emails
```bash
curl -X POST https://api.example.com/query \
  -H "Content-Type: application/json" \
  -d '{
    "session_id":"SESSION_ID",
    "user_id":"user@gmail.com",
    "query":"How many unread emails?",
    "time_range_days":7
  }'
```

## Troubleshooting

### Common Issues

#### Lambda Timeout
- **Symptom**: 60-second timeout errors
- **Solution**: Increase memory (more memory = more CPU)
- **Command**:
  ```bash
  aws lambda update-function-configuration \
    --function-name email-intelligence-query-production \
    --timeout 90 \
    --memory-size 1536
  ```

#### KMS Decryption Failure
- **Symptom**: "Failed to decrypt data" errors
- **Solution**: Check Lambda IAM role has KMS permissions
- **Fix**: Update IAM policy in CloudFormation template

#### Gmail API Quota Exceeded
- **Symptom**: 429 errors from Gmail API
- **Solution**: Implement exponential backoff
- **Monitor**: Check quota at [Google Cloud Console](https://console.cloud.google.com/apis/api/gmail.googleapis.com/quotas)

## Performance Optimization

### Cold Start Reduction
```python
# Keep connections warm
if 'secrets_service' not in globals():
    secrets_service = SecretsService()
```

### Caching
- Secrets cached in-memory (Lambda container reuse)
- Consider ElastiCache for session data (future)

### Batch Processing
- Fetch emails in parallel where possible
- Use asyncio for concurrent API calls

## Security Best Practices

- ✅ Never log tokens or PII
- ✅ Use structured logging with sanitization
- ✅ Validate all inputs before processing
- ✅ Enforce rate limits
- ✅ Use least-privilege IAM roles
- ✅ Rotate secrets regularly
- ✅ Enable CloudTrail for auditing

## Cost Optimization

### Free Tier Usage
- Lambda: 1M requests, 400k GB-seconds/month
- DynamoDB: 25 GB storage, 25 WCU, 25 RCU
- Secrets Manager: No free tier ($0.40/secret/month)

### Tips
- Use on-demand DynamoDB billing
- Delete old CloudWatch logs (set retention to 7 days)
- Monitor with Cost Explorer
- Consider Reserved Capacity for production

## Contributing

1. Create feature branch
2. Write tests (maintain >80% coverage)
3. Update documentation
4. Submit PR with description

## License

MIT License - See LICENSE file
