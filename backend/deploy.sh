#!/bin/bash
set -e

# Email Intelligence Backend Deployment Script
# Usage: ./deploy.sh [environment]
# Example: ./deploy.sh production

ENVIRONMENT="${1:-production}"
STACK_NAME="email-intelligence-${ENVIRONMENT}"
REGION="${AWS_REGION:-us-east-1}"

echo "================================================"
echo "Email Intelligence Backend Deployment"
echo "Environment: ${ENVIRONMENT}"
echo "Stack: ${STACK_NAME}"
echo "Region: ${REGION}"
echo "================================================"

# Check prerequisites
echo "Checking prerequisites..."
command -v aws >/dev/null 2>&1 || { echo "AWS CLI not found. Install it first."; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "Python 3 not found. Install it first."; exit 1; }
command -v zip >/dev/null 2>&1 || { echo "zip not found. Install it first."; exit 1; }

# Get AWS account ID
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "AWS Account ID: ${AWS_ACCOUNT_ID}"

# Clean previous build
echo "Cleaning previous build..."
rm -rf build/
rm -f lambda-deployment.zip
mkdir build/

# Create virtual environment and install dependencies
echo "Installing dependencies..."
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt -q

# Copy dependencies to build directory
echo "Packaging Lambda code..."
pip install -r requirements.txt -t build/ -q

# Copy source code
cp -r src/* build/

# Create deployment package
cd build
zip -r ../lambda-deployment.zip . -q
cd ..

PACKAGE_SIZE=$(du -h lambda-deployment.zip | cut -f1)
echo "Package size: ${PACKAGE_SIZE}"

# Create S3 bucket for Lambda code (if it doesn't exist)
BUCKET_NAME="email-intelligence-lambda-${AWS_ACCOUNT_ID}"
echo "Checking S3 bucket: ${BUCKET_NAME}..."

if ! aws s3 ls "s3://${BUCKET_NAME}" 2>&1 | grep -q 'NoSuchBucket'; then
    echo "Bucket exists"
else
    echo "Creating S3 bucket..."
    aws s3 mb "s3://${BUCKET_NAME}" --region ${REGION}

    # Enable versioning
    aws s3api put-bucket-versioning \
        --bucket ${BUCKET_NAME} \
        --versioning-configuration Status=Enabled
fi

# Upload Lambda package to S3
echo "Uploading Lambda package to S3..."
aws s3 cp lambda-deployment.zip "s3://${BUCKET_NAME}/lambda-deployment-$(date +%Y%m%d-%H%M%S).zip"
aws s3 cp lambda-deployment.zip "s3://${BUCKET_NAME}/lambda-deployment-latest.zip"

# Check if stack exists
echo "Checking CloudFormation stack..."
if aws cloudformation describe-stacks --stack-name ${STACK_NAME} --region ${REGION} >/dev/null 2>&1; then
    STACK_EXISTS=true
    echo "Stack exists, will update"
else
    STACK_EXISTS=false
    echo "Stack does not exist, will create"
fi

# Deploy or update CloudFormation stack
echo "Deploying infrastructure..."
if [ "$STACK_EXISTS" = true ]; then
    aws cloudformation update-stack \
        --stack-name ${STACK_NAME} \
        --template-body file://infrastructure/cloudformation-template.yaml \
        --parameters ParameterKey=Environment,ParameterValue=${ENVIRONMENT} \
        --capabilities CAPABILITY_NAMED_IAM \
        --region ${REGION}

    echo "Waiting for stack update to complete..."
    aws cloudformation wait stack-update-complete \
        --stack-name ${STACK_NAME} \
        --region ${REGION}
else
    aws cloudformation create-stack \
        --stack-name ${STACK_NAME} \
        --template-body file://infrastructure/cloudformation-template.yaml \
        --parameters ParameterKey=Environment,ParameterValue=${ENVIRONMENT} \
        --capabilities CAPABILITY_NAMED_IAM \
        --region ${REGION}

    echo "Waiting for stack creation to complete..."
    aws cloudformation wait stack-create-complete \
        --stack-name ${STACK_NAME} \
        --region ${REGION}
fi

# Update Lambda function code
echo "Updating Lambda functions..."
FUNCTIONS=(
    "email-intelligence-auth-${ENVIRONMENT}"
    "email-intelligence-query-${ENVIRONMENT}"
    "email-intelligence-health-${ENVIRONMENT}"
)

for FUNCTION in "${FUNCTIONS[@]}"; do
    echo "Updating ${FUNCTION}..."
    aws lambda update-function-code \
        --function-name ${FUNCTION} \
        --s3-bucket ${BUCKET_NAME} \
        --s3-key lambda-deployment-latest.zip \
        --region ${REGION} \
        --output json > /dev/null
done

# Get stack outputs
echo "Getting stack outputs..."
API_ENDPOINT=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' \
    --output text \
    --region ${REGION})

DYNAMODB_TABLE=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[?OutputKey==`UserTokenTableName`].OutputValue' \
    --output text \
    --region ${REGION})

# Test health endpoint
echo "Testing health endpoint..."
HEALTH_RESPONSE=$(curl -s -X GET "${API_ENDPOINT}/health")
if echo "${HEALTH_RESPONSE}" | grep -q "healthy"; then
    echo "✓ Health check passed"
else
    echo "✗ Health check failed"
    echo "Response: ${HEALTH_RESPONSE}"
fi

# Cleanup
echo "Cleaning up build artifacts..."
rm -rf build/
rm -f lambda-deployment.zip
deactivate

echo ""
echo "================================================"
echo "Deployment Complete!"
echo "================================================"
echo "API Endpoint: ${API_ENDPOINT}"
echo "DynamoDB Table: ${DYNAMODB_TABLE}"
echo ""
echo "Next steps:"
echo "1. Update OAuth redirect URI in Google Console:"
echo "   ${API_ENDPOINT}/auth/callback"
echo ""
echo "2. Update Android app configuration:"
echo "   API_BASE_URL=${API_ENDPOINT}"
echo ""
echo "3. Test authentication flow"
echo "================================================"
