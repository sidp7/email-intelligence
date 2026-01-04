# Email Intelligence MVP - Quick Start Guide

**5-minute setup for developers**

## Prerequisites

Install these first:
- AWS CLI (configured)
- Python 3.11+
- Android Studio
- Google Cloud account
- Anthropic API key

## 1. Backend Setup (10 minutes)

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create OAuth secret
aws secretsmanager create-secret \
  --name email-intelligence/oauth \
  --secret-string '{
    "client_id": "YOUR_GOOGLE_WEB_CLIENT_ID",
    "client_secret": "YOUR_GOOGLE_WEB_CLIENT_SECRET",
    "redirect_uri": "https://PLACEHOLDER/auth/callback"
  }'

# Create LLM secret
aws secretsmanager create-secret \
  --name email-intelligence/llm \
  --secret-string '{
    "provider": "anthropic",
    "api_key": "YOUR_ANTHROPIC_API_KEY",
    "model": "claude-3-5-sonnet-20241022"
  }'

# Deploy!
chmod +x deploy.sh
./deploy.sh production

# Save the API endpoint URL from output
```

## 2. Update Google OAuth (2 minutes)

1. Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Edit your Web OAuth client
3. Add redirect URI: `https://YOUR_API_GATEWAY_URL/auth/callback`
4. Update secret with actual URL:

```bash
API_URL="YOUR_API_GATEWAY_URL_HERE"
aws secretsmanager update-secret \
  --secret-id email-intelligence/oauth \
  --secret-string "{
    \"client_id\": \"YOUR_CLIENT_ID\",
    \"client_secret\": \"YOUR_CLIENT_SECRET\",
    \"redirect_uri\": \"${API_URL}/auth/callback\"
  }"
```

## 3. Android Setup (5 minutes)

```bash
cd android/EmailIntelligence

# Create local.properties
cat > local.properties <<EOF
sdk.dir=/path/to/Android/sdk
API_BASE_URL=YOUR_API_GATEWAY_URL
GOOGLE_CLIENT_ID=YOUR_ANDROID_CLIENT_ID.apps.googleusercontent.com
EOF

# Open in Android Studio
# File > Open > select android/EmailIntelligence

# Sync Gradle
# Build > Make Project

# Run on device
# Run > Run 'app'
```

## 4. Test It! (2 minutes)

### Backend Test

```bash
# Test health endpoint
curl -X GET "YOUR_API_URL/health"

# Expected: {"success":true,"data":{"status":"healthy",...}}
```

### Android Test

1. Launch app on device/emulator
2. Tap "Sign in with Google"
3. Select your Gmail account
4. Grant gmail.readonly permission
5. Enter query: "How many emails did I get today?"
6. Verify you get a response with count, summary, and senders

## Common Issues

### "Invalid OAuth code"
- ✅ Check redirect URI matches exactly (including `/auth/callback`)
- ✅ Verify using Web client ID (not Android) in backend secret

### "Failed to authenticate"
- ✅ Check both secrets exist in Secrets Manager
- ✅ Verify Lambda has permissions to read secrets
- ✅ Check CloudWatch logs for detailed error

### Android build fails
- ✅ Sync Gradle (File > Sync Project with Gradle Files)
- ✅ Check JDK is version 17
- ✅ Verify local.properties has correct paths

## Next Steps

1. **Read full documentation**
   - [README.md](README.md) - Project overview
   - [docs/SETUP.md](docs/SETUP.md) - Complete setup guide
   - [docs/API.md](docs/API.md) - API reference

2. **Configure for production**
   - Set up CloudWatch alarms
   - Enable DynamoDB backups
   - Configure custom domain
   - Get Google OAuth verified

3. **Customize**
   - Update branding in Android app
   - Adjust rate limits
   - Modify query time ranges
   - Change LLM model

## Project Structure

```
email-intelligence-mvp/
├── backend/          # Python backend (AWS Lambda)
├── android/          # Android app (Kotlin + Compose)
├── docs/             # Documentation
├── README.md         # Main docs
└── QUICKSTART.md     # This file
```

## Support

- **Issues**: Check [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
- **API Docs**: See [docs/API.md](docs/API.md)
- **Setup Help**: See [docs/SETUP.md](docs/SETUP.md)

## Useful Commands

```bash
# Backend
cd backend
./deploy.sh production              # Deploy to AWS
pytest tests/ -v                    # Run tests
aws logs tail /aws/lambda/... --follow  # View logs

# Android
cd android/EmailIntelligence
./gradlew assembleDebug             # Build debug APK
./gradlew test                      # Run unit tests
./gradlew installDebug              # Install on device

# Monitoring
aws cloudwatch get-metric-statistics ...  # Check metrics
aws cloudformation describe-stacks ...    # View stack
```

---

**Time to first query: ~20 minutes** 🚀
