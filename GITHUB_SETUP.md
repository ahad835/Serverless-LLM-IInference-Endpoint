# GitHub Actions Setup Guide

This guide walks you through setting up CI/CD for your Serverless LLM API.

## Prerequisites

- GitHub account
- AWS account with administrative access
- Repository created on GitHub

## Step 1: Create AWS IAM Role for GitHub Actions

### 1.1 Create OIDC Identity Provider

```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

### 1.2 Create Trust Policy

Create file `github-trust-policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::YOUR_ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:YOUR_GITHUB_USERNAME/serverless-llm-api:*"
        }
      }
    }
  ]
}
```

Replace:
- `YOUR_ACCOUNT_ID` with your AWS account ID
- `YOUR_GITHUB_USERNAME` with your GitHub username

### 1.3 Create IAM Role

```bash
aws iam create-role \
  --role-name GitHubActionsRole \
  --assume-role-policy-document file://github-trust-policy.json
```

### 1.4 Attach Policies

For simplicity, attach PowerUserAccess (or create custom policy for production):

```bash
aws iam attach-role-policy \
  --role-name GitHubActionsRole \
  --policy-arn arn:aws:iam::aws:policy/PowerUserAccess
```

**For Production**: Create a custom policy with only these permissions:
- CDK deployment permissions
- Lambda: CreateFunction, UpdateFunctionCode, etc.
- API Gateway: Create*, Update*, Delete*
- IAM: CreateRole, AttachRolePolicy (for Lambda role)
- CloudWatch Logs: CreateLogGroup, PutRetentionPolicy

### 1.5 Get Role ARN

```bash
aws iam get-role --role-name GitHubActionsRole --query 'Role.Arn' --output text
```

Save this ARN for the next step.

## Step 2: Configure GitHub Secrets

1. Go to your GitHub repository
2. Click **Settings** → **Secrets and variables** → **Actions**
3. Click **New repository secret**
4. Add secret:
   - Name: `AWS_ROLE_ARN`
   - Value: `arn:aws:iam::YOUR_ACCOUNT_ID:role/GitHubActionsRole`

## Step 3: Bootstrap CDK (One-time)

Before the first deployment, bootstrap CDK in your AWS account:

```bash
# Set your AWS credentials
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1

# Bootstrap
cd infrastructure
cdk bootstrap
```

This creates an S3 bucket and other resources CDK needs.

## Step 4: Enable Bedrock Model Access

1. Go to AWS Console → Amazon Bedrock
2. Click **Model access** in left sidebar
3. Click **Manage model access**
4. Select **Claude 3 Haiku**
5. Click **Request model access**
6. Wait for approval (usually instant for Claude models)

## Step 5: Push to GitHub

```bash
# Initialize git (if not already done)
git init

# Add all files
git add .

# Commit
git commit -m "Initial commit: Serverless LLM API"

# Add remote
git remote add origin https://github.com/YOUR_USERNAME/serverless-llm-api.git

# Push
git push -u origin main
```

## Step 6: Verify Pipeline

1. Go to GitHub repository → **Actions** tab
2. You should see the workflow running
3. Wait for all jobs to complete

### Expected Pipeline Flow

```
┌─────────────────────┐
│  Quality Checks     │
│  - Lint             │
│  - Security Scan    │
│  - Unit Tests       │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Deploy             │  (main branch only)
│  - CDK Diff         │
│  - CDK Deploy       │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Integration Test   │
│  - Test API         │
└─────────────────────┘
```

## Step 7: Get API Endpoint

After successful deployment:

1. Go to **Actions** tab
2. Click on the latest workflow run
3. Click on **Deploy** job
4. Expand **CDK Deploy** step
5. Look for output like:
   ```
   ServerlessLlmStack.ApiEndpoint = https://abc123.execute-api.us-east-1.amazonaws.com/prod/infer
   ```

Or check AWS Console:
- Go to **API Gateway** → **LlmApi** → **Stages** → **prod**

## Step 8: Test Your API

```bash
curl -X POST https://YOUR_API_ENDPOINT/infer \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is 2+2?"}'
```

Or use the test script:

```bash
pip install requests
python test_api.py https://YOUR_API_ENDPOINT/infer
```

## Troubleshooting

### Pipeline Fails on Deploy

**Error**: "Unable to assume role"
- **Fix**: Verify GitHub secret `AWS_ROLE_ARN` is correct
- **Fix**: Check OIDC provider is created with correct thumbprint

**Error**: "Bedrock model access denied"
- **Fix**: Enable model access in Bedrock console
- **Fix**: Verify IAM role has `bedrock:InvokeModel` permission

**Error**: "CDK bootstrap required"
- **Fix**: Run `cdk bootstrap` manually (see Step 3)

### Integration Tests Fail

**Error**: "Invalid response from API"
- **Fix**: Check Lambda logs in CloudWatch
- **Fix**: Verify Bedrock quota limits
- **Fix**: Enable mock mode: `cdk deploy --context mock_mode=true`

### High Costs

- Check CloudWatch logs for unexpected invocations
- Verify API Gateway throttling is enabled
- Review Bedrock usage in AWS Cost Explorer

## Development Workflow

### Making Changes

1. Create feature branch: `git checkout -b feature/my-change`
2. Make changes
3. Run tests locally: `make test`
4. Push: `git push origin feature/my-change`
5. Create Pull Request
6. Pipeline runs quality checks
7. Merge to `main` when ready
8. Auto-deploys to AWS

### Testing Without Bedrock

Deploy in mock mode for testing:

```bash
cdk deploy --context mock_mode=true
```

Or modify `cdk.json`:
```json
{
  "context": {
    "mock_mode": "true"
  }
}
```

## Security Best Practices

1. **Rotate AWS credentials regularly**
2. **Use least-privilege IAM policies** (not PowerUserAccess in production)
3. **Enable AWS CloudTrail** for audit logging
4. **Add authentication** to API (API keys, IAM, Cognito)
5. **Enable WAF** for DDoS protection
6. **Use Secrets Manager** for sensitive configuration

## Cost Monitoring

Set up AWS Budget:

```bash
aws budgets create-budget \
  --account-id YOUR_ACCOUNT_ID \
  --budget file://budget.json \
  --notifications-with-subscribers file://notifications.json
```

Example `budget.json`:
```json
{
  "BudgetName": "ServerlessLLM-Monthly",
  "BudgetLimit": {
    "Amount": "10",
    "Unit": "USD"
  },
  "TimeUnit": "MONTHLY",
  "BudgetType": "COST"
}
```

## Next Steps

1. **Add authentication**: Implement API key or IAM auth
2. **Set up alarms**: CloudWatch alarms for errors/throttling
3. **Add caching**: DynamoDB for response caching
4. **Enable X-Ray**: Distributed tracing
5. **Multi-region**: Deploy to multiple regions for HA

## Resources

- [GitHub Actions OIDC](https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services)
- [CDK Best Practices](https://docs.aws.amazon.com/cdk/v2/guide/best-practices.html)
- [Bedrock Pricing](https://aws.amazon.com/bedrock/pricing/)
