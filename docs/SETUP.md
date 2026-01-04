# Setup Guide - Email Intelligence MVP

Complete step-by-step guide for deploying the Email Intelligence MVP on AWS and configuring the Android app.

## Prerequisites

### Required Accounts
- [ ] AWS account (Free Tier eligible)
- [ ] Google Cloud Platform account
- [ ] Anthropic account (for Claude API)

### Development Tools
- [ ] AWS CLI 2.x installed and configured
- [ ] Python 3.11+
- [ ] Node.js 18+ (for AWS CDK)
- [ ] Android Studio Hedgehog or later
- [ ] JDK 17
- [ ] Git

## Part 1: Google Cloud Setup

### 1.1 Create Google Cloud Project

```bash
# Install gcloud CLI if not already installed
# https://cloud.google.com/sdk/docs/install

# Login to Google Cloud
gcloud auth login

# Create new project
gcloud projects create email-intelligence-mvp --name="Email Intelligence"

# Set active project
gcloud config set project email-intelligence-mvp
```

### 1.2 Enable Gmail API

```bash
# Enable Gmail API
gcloud services enable gmail.googleapis.com

# Verify
gcloud services list --enabled | grep gmail
```

### 1.3 Create OAuth 2.0 Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Navigate to **APIs & Services** > **Credentials**
3. Click **Create Credentials** > **OAuth client ID**

#### Web Application (for backend callback)
- **Application type**: Web application
- **Name**: Email Intelligence Backend
- **Authorized redirect URIs**:
  - `https://YOUR_API_GATEWAY_URL/auth/callback` (update after AWS deployment)
- Click **Create**
- **Save** the Client ID and Client Secret

#### Android Application
- **Application type**: Android
- **Name**: Email Intelligence Android
- **Package name**: `com.email.intelligence`
- **SHA-1 certificate fingerprint**:

```bash
# Get debug SHA-1
keytool -list -v -keystore ~/.android/debug.keystore -alias androiddebugkey -storepass android -keypass android

# Get release SHA-1 (create release keystore first)
keytool -genkey -v -keystore release.keystore -alias email-intelligence -keyalg RSA -keysize 2048 -validity 10000
keytool -list -v -keystore release.keystore -alias email-intelligence
```

### 1.4 Configure OAuth Consent Screen

1. Go to **APIs & Services** > **OAuth consent screen**
2. **User Type**: External
3. Fill in required fields:
   - **App name**: Email Intelligence
   - **User support email**: your-email@example.com
   - **App logo**: 512x512 PNG (optional for testing)
   - **Application home page**: https://example.com (update with actual URL)
   - **Privacy Policy**: https://example.com/privacy (publish PRIVACY.md first)
   - **Terms of Service**: https://example.com/terms (publish TERMS.md first)
4. **Scopes**: Add `https://www.googleapis.com/auth/gmail.readonly`
5. **Test users**: Add your Gmail address for testing
6. Click **Save and Continue**

### 1.5 Prepare for Verification (Pre-production)

Before public launch, you must complete OAuth verification:

1. Record a screen recording showing:
   - OAuth consent flow
   - Scope usage (gmail.readonly)
   - Data handling
   - User deletion flow
2. Prepare justification for gmail.readonly scope
3. Submit verification request at [OAuth Verification](https://support.google.com/cloud/answer/9110914)

**Note**: Verification takes 4-6 weeks. Use test users during development.

## Part 2: AWS Backend Setup

### 2.1 Configure AWS CLI

```bash
# Configure AWS credentials
aws configure
# AWS Access Key ID: YOUR_ACCESS_KEY
# AWS Secret Access Key: YOUR_SECRET_KEY
# Default region: us-east-1
# Default output format: json

# Verify configuration
aws sts get-caller-identity
```

### 2.2 Create Secrets in AWS Secrets Manager

```bash
# OAuth secret
aws secretsmanager create-secret \
  --name email-intelligence/oauth \
  --description "Google OAuth credentials" \
  --secret-string '{
    "client_id": "YOUR_GOOGLE_WEB_CLIENT_ID",
    "client_secret": "YOUR_GOOGLE_WEB_CLIENT_SECRET",
    "redirect_uri": "https://PLACEHOLDER/auth/callback"
  }' \
  --region us-east-1

# LLM secret
aws secretsmanager create-secret \
  --name email-intelligence/llm \
  --description "LLM API credentials" \
  --secret-string '{
    "provider": "anthropic",
    "api_key": "YOUR_ANTHROPIC_API_KEY",
    "model": "claude-3-5-sonnet-20241022"
  }' \
  --region us-east-1

# Verify secrets created
aws secretsmanager list-secrets --region us-east-1
```

### 2.3 Deploy Infrastructure with CloudFormation

```bash
cd backend/infrastructure

# Validate template
aws cloudformation validate-template \
  --template-body file://cloudformation-template.yaml

# Create stack
aws cloudformation create-stack \
  --stack-name email-intelligence-prod \
  --template-body file://cloudformation-template.yaml \
  --parameters ParameterKey=Environment,ParameterValue=production \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1

# Wait for completion (takes ~5 minutes)
aws cloudformation wait stack-create-complete \
  --stack-name email-intelligence-prod \
  --region us-east-1

# Get outputs
aws cloudformation describe-stacks \
  --stack-name email-intelligence-prod \
  --query 'Stacks[0].Outputs' \
  --region us-east-1
```

**Save the API Gateway URL from outputs!**

### 2.4 Update OAuth Redirect URI

```bash
# Get API Gateway URL
API_URL=$(aws cloudformation describe-stacks \
  --stack-name email-intelligence-prod \
  --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' \
  --output text \
  --region us-east-1)

echo "API Endpoint: $API_URL"

# Update secret with actual redirect URI
aws secretsmanager update-secret \
  --secret-id email-intelligence/oauth \
  --secret-string "{
    \"client_id\": \"YOUR_GOOGLE_WEB_CLIENT_ID\",
    \"client_secret\": \"YOUR_GOOGLE_WEB_CLIENT_SECRET\",
    \"redirect_uri\": \"${API_URL}/auth/callback\"
  }" \
  --region us-east-1
```

Also update in Google Cloud Console:
1. Go to **Credentials** > Edit Web Client
2. Add `${API_URL}/auth/callback` to Authorized redirect URIs

### 2.5 Package and Deploy Lambda Functions

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Package Lambda code
mkdir -p build
pip install -r requirements.txt -t build/
cp -r src/* build/

# Create deployment package
cd build
zip -r ../lambda-deployment.zip .
cd ..

# Upload to S3 (create bucket first)
aws s3 mb s3://email-intelligence-lambda-code-${AWS_ACCOUNT_ID} --region us-east-1
aws s3 cp lambda-deployment.zip s3://email-intelligence-lambda-code-${AWS_ACCOUNT_ID}/

# Update Lambda functions
aws lambda update-function-code \
  --function-name email-intelligence-auth-production \
  --s3-bucket email-intelligence-lambda-code-${AWS_ACCOUNT_ID} \
  --s3-key lambda-deployment.zip \
  --region us-east-1

aws lambda update-function-code \
  --function-name email-intelligence-query-production \
  --s3-bucket email-intelligence-lambda-code-${AWS_ACCOUNT_ID} \
  --s3-key lambda-deployment.zip \
  --region us-east-1

aws lambda update-function-code \
  --function-name email-intelligence-health-production \
  --s3-bucket email-intelligence-lambda-code-${AWS_ACCOUNT_ID} \
  --s3-key lambda-deployment.zip \
  --region us-east-1
```

### 2.6 Test Backend

```bash
# Test health endpoint
curl -X GET "${API_URL}/health"

# Should return:
# {"success":true,"data":{"status":"healthy",...},...}
```

## Part 3: Android App Setup

### 3.1 Clone and Configure

```bash
cd android/EmailIntelligence

# Create local.properties
cat > local.properties <<EOF
sdk.dir=/path/to/Android/sdk
API_BASE_URL=${API_URL}
GOOGLE_CLIENT_ID=YOUR_ANDROID_CLIENT_ID.apps.googleusercontent.com
EOF
```

### 3.2 Update gradle.properties (optional)

```properties
# gradle.properties
android.useAndroidX=true
android.enableJetifier=true
org.gradle.jvmargs=-Xmx2048m
```

### 3.3 Sync and Build

```bash
# Open in Android Studio
# File > Open > select android/EmailIntelligence

# Or build from command line
./gradlew clean assembleDebug

# Install on device
./gradlew installDebug
```

### 3.4 Create Release Build

```bash
# Generate signed APK
./gradlew assembleRelease

# Sign APK (if not using signing config)
jarsigner -verbose \
  -sigalg SHA256withRSA \
  -digestalg SHA-256 \
  -keystore release.keystore \
  app/build/outputs/apk/release/app-release-unsigned.apk \
  email-intelligence

# Zipalign
zipalign -v 4 \
  app/build/outputs/apk/release/app-release-unsigned.apk \
  app/build/outputs/apk/release/app-release.apk
```

## Part 4: Testing

### 4.1 Backend Tests

```bash
cd backend

# Run unit tests
pytest tests/ -v --cov=src --cov-report=html

# Load testing (optional)
pip install locust
locust -f tests/load_test.py
```

### 4.2 Android Tests

```bash
cd android/EmailIntelligence

# Unit tests
./gradlew test

# Instrumented tests (requires emulator/device)
./gradlew connectedAndroidTest
```

### 4.3 End-to-End Test

1. Launch Android app
2. Tap "Sign in with Google"
3. Authorize gmail.readonly scope
4. Enter query: "How many emails did I get yesterday?"
5. Verify response includes:
   - Count
   - Summary
   - Sender list
   - Highlights

## Part 5: Monitoring and Maintenance

### 5.1 CloudWatch Dashboards

```bash
# View Lambda logs
aws logs tail /aws/lambda/email-intelligence-query-production --follow

# View API Gateway logs
aws logs tail /aws/apigateway/email-intelligence-api-production --follow
```

### 5.2 Cost Monitoring

```bash
# Check current month costs
aws ce get-cost-and-usage \
  --time-period Start=$(date -d "1 month ago" +%Y-%m-01),End=$(date +%Y-%m-%d) \
  --granularity MONTHLY \
  --metrics BlendedCost \
  --region us-east-1
```

### 5.3 Security Audits

```bash
# Check IAM policies
aws iam get-policy-version \
  --policy-arn arn:aws:iam::${AWS_ACCOUNT_ID}:policy/email-intelligence-lambda-policy \
  --version-id v1

# Check DynamoDB encryption
aws dynamodb describe-table \
  --table-name email-intelligence-users-production \
  --query 'Table.SSEDescription' \
  --region us-east-1
```

## Part 6: Troubleshooting

### Common Issues

#### "Invalid OAuth code" error
- Verify redirect URI matches exactly (trailing slash matters)
- Check client ID matches web client (not Android client)
- Ensure code is used within 60 seconds

#### "Session expired" error
- Check DynamoDB token expiration
- Verify KMS encryption key permissions
- Test token decryption manually

#### Lambda timeout
- Increase memory allocation (current: 1024MB for query function)
- Check Gmail API response times
- Optimize email fetching (reduce max_results)

#### Android build errors
- Sync Gradle files
- Invalidate caches (File > Invalidate Caches)
- Check JDK version (must be 17)

## Part 7: Production Checklist

Before launching to production:

- [ ] Complete Google OAuth verification
- [ ] Publish Privacy Policy and Terms at public URLs
- [ ] Update OAuth consent screen with real URLs
- [ ] Configure production keystore for Android
- [ ] Enable CloudWatch alarms
- [ ] Set up CloudFormation drift detection
- [ ] Configure DynamoDB backups
- [ ] Test disaster recovery procedures
- [ ] Review security group rules
- [ ] Enable AWS WAF (optional, additional cost)
- [ ] Configure custom domain for API Gateway
- [ ] Set up SSL certificate via ACM
- [ ] Create Google Play Store listing
- [ ] Submit app for Play Store review

## Support

For issues or questions:
- **GitHub Issues**: [Link to repository]
- **Email**: support@example.com
- **Documentation**: [Link to docs]
