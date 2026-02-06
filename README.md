# Serverless LLM Inference API

A minimal, production-ready serverless API for LLM inference using AWS Lambda, API Gateway, and Amazon Bedrock.

## 🏗️ Architecture

### High-Level Design

```
┌─────────┐      ┌──────────────┐      ┌─────────────┐      ┌──────────────┐
│ Client  │─────▶│ API Gateway  │─────▶│   Lambda    │─────▶│   Bedrock    │
└─────────┘      └──────────────┘      └─────────────┘      └──────────────┘
                        │                      │
                        │                      │
                        ▼                      ▼
                 ┌──────────────┐      ┌─────────────┐
                 │ CloudWatch   │      │     IAM     │
                 │    Logs      │      │    Role     │
                 └──────────────┘      └─────────────┘
```

### Components

1. **API Gateway (REST API)**
   - Single endpoint: `POST /infer`
   - Handles request validation and routing
   - CORS enabled for cross-origin requests
   - Rate limiting: 10 requests/second, burst 20
   - CloudWatch logging enabled

2. **Lambda Function**
   - Runtime: Python 3.11
   - Memory: 512 MB
   - Timeout: 30 seconds
   - Environment-based configuration
   - Mock mode for testing without Bedrock access

3. **Amazon Bedrock**
   - Model: Claude 3 Haiku (cost-effective, fast)
   - On-demand pricing
   - Invocation via boto3 SDK

4. **IAM Role**
   - Principle of least privilege
   - CloudWatch Logs write permissions
   - Bedrock InvokeModel (limited to specific model)
   - No persistent storage permissions (not needed)

## 📋 Prerequisites

- **AWS Account** with appropriate permissions
- **AWS CLI** configured with credentials
- **Python 3.11+**
- **Node.js 18+** (for AWS CDK)
- **Git** and **GitHub** account

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone <your-repo-url>
cd serverless-llm-api
```

### 2. Install Dependencies

```bash
# Install CDK globally
npm install -g aws-cdk

# Install Python dependencies
pip install -r requirements.txt
```

### 3. Configure AWS

Ensure AWS credentials are configured:

```bash
aws configure
```

Or use environment variables:

```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1
```

### 4. Bootstrap CDK (First Time Only)

```bash
cd infrastructure
cdk bootstrap
```

### 5. Deploy

```bash
cdk deploy
```

The deployment will output your API endpoint URL.

### 6. Test the API

```bash
# Replace with your actual API endpoint
curl -X POST https://your-api-id.execute-api.us-east-1.amazonaws.com/prod/infer \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is the capital of France?"}'
```

Expected response:

```json
{
  "response": "The capital of France is Paris.",
  "model": "anthropic.claude-3-haiku-20240307-v1:0",
  "mock_mode": false
}
```

## 🧪 Testing

### Run Unit Tests

```bash
# From project root
pytest tests/ -v

# With coverage
pytest tests/ --cov=lambda --cov-report=html
```

### Mock Mode Testing

Deploy with mock mode (no Bedrock required):

```bash
cd infrastructure
cdk deploy --context mock_mode=true
```

This allows testing the infrastructure without Bedrock access or costs.

## 🔐 IAM Permissions

### Lambda Execution Role

The Lambda function has the following minimal permissions:

1. **CloudWatch Logs** (Managed Policy)
   - `logs:CreateLogGroup`
   - `logs:CreateLogStream`
   - `logs:PutLogEvents`

2. **Amazon Bedrock** (Custom Policy)
   - `bedrock:InvokeModel`
   - Resource: `arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0`

### Why These Permissions?

- **CloudWatch Logs**: Essential for debugging and monitoring
- **Bedrock InvokeModel**: Only permission needed for inference
- **Resource-level restriction**: Limited to specific model ARN
- **No storage permissions**: No S3, DynamoDB (not required by spec)
- **No VPC permissions**: Not needed for public API

### GitHub Actions Deployment

For CI/CD, create an IAM role with OIDC trust policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::{ACCOUNT_ID}:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:{GITHUB_USERNAME}/{REPO_NAME}:*"
        }
      }
    }
  ]
}
```

Attach these managed policies to the role:
- `PowerUserAccess` (or custom policy with CDK deployment permissions)

## 💰 Cost Considerations

### Estimated Monthly Costs (for 10,000 requests)

| Service | Pricing | Cost |
|---------|---------|------|
| **API Gateway** | $3.50 per million requests | $0.04 |
| **Lambda** | $0.20 per 1M requests + $0.0000166667 per GB-second | ~$0.02 |
| **Bedrock (Claude Haiku)** | $0.25 per 1M input tokens, $1.25 per 1M output tokens | ~$2.50 |
| **CloudWatch Logs** | $0.50 per GB ingested | ~$0.10 |
| **Total** | | **~$2.66/month** |

### Cost Optimization Strategies

1. **Model Selection**
   - Claude 3 Haiku: Most cost-effective for simple tasks
   - Alternative: Claude 3 Sonnet for more complex reasoning (5x cost)

2. **Request Batching**
   - Current design: One request = one Bedrock call
   - Future: Implement batching for high-volume scenarios

3. **Caching** (Not Implemented - Future Enhancement)
   - Add DynamoDB or ElastiCache for response caching
   - Cache common prompts to reduce Bedrock calls

4. **Rate Limiting**
   - API Gateway throttling prevents cost overruns
   - Current: 10 req/sec, burst 20

5. **Log Retention**
   - CloudWatch logs: 7 days (adjustable)
   - Reduce to 1 day for lower costs

6. **Provisioned Concurrency**
   - Not used (costs ~$30/month per instance)
   - Acceptable cold start latency (~1-2 seconds)

### Free Tier Eligible

- Lambda: 1M requests/month, 400,000 GB-seconds
- API Gateway: 1M requests/month (first 12 months)
- CloudWatch Logs: 5 GB ingestion

## 🔧 Configuration

### Environment Variables

Set in CDK stack (`infrastructure/serverless_llm_stack.py`):

| Variable | Default | Description |
|----------|---------|-------------|
| `MODEL_ID` | `anthropic.claude-3-haiku-20240307-v1:0` | Bedrock model identifier |
| `MOCK_MODE` | `false` | Enable mock responses |
| `MAX_TOKENS` | `512` | Maximum output tokens |

### Context Parameters

Set in `cdk.json` or via CLI:

```bash
cdk deploy --context mock_mode=true --context model_id=anthropic.claude-3-sonnet-20240229-v1:0
```

## 🔄 CI/CD Pipeline

### GitHub Actions Workflow

**Trigger**: Push to `main` or `develop`, Pull Requests

**Stages**:

1. **Quality Checks**
   - Linting (flake8)
   - Security scan (bandit)
   - Unit tests (pytest)
   - Code coverage

2. **Deploy** (main branch only)
   - CDK diff (preview changes)
   - CDK deploy
   - Save outputs

3. **Integration Test**
   - Test deployed API endpoint
   - Verify response format

### Setup GitHub Secrets

Required secrets:

```
AWS_ROLE_ARN=arn:aws:iam::123456789012:role/GitHubActionsRole
```

## 🚨 Error Handling

### API Responses

| Status Code | Description | Example |
|-------------|-------------|---------|
| 200 | Success | Inference completed |
| 400 | Bad Request | Missing/invalid prompt |
| 500 | Server Error | Bedrock API failure |

### Lambda Behavior

- **Input Validation**: Checks for prompt existence, type, length
- **Bedrock Errors**: Caught and returned as 500 with error message
- **Timeout**: 30 seconds (configurable)
- **Retries**: None (client should retry on 500)

## 📊 Monitoring

### CloudWatch Metrics

- **API Gateway**: Request count, latency, 4xx/5xx errors
- **Lambda**: Invocations, duration, errors, throttles
- **Custom**: None implemented (future: business metrics)

### Logs

Logs available in CloudWatch:
- API Gateway: `/aws/apigateway/LlmApi`
- Lambda: `/aws/lambda/ServerlessLlmStack-LlmInferenceFunction-xxx`

Search patterns:
```
# Errors
{ $.level = "ERROR" }

# Slow requests
{ $.duration > 5000 }
```

## 🔮 Future Improvements

### Short-term (Production Readiness)

1. **Authentication**
   - Add API key authentication
   - Or: IAM-based authorization
   - Or: Cognito user pools

2. **Response Validation**
   - Schema validation for responses
   - Content filtering for inappropriate outputs

3. **Enhanced Monitoring**
   - CloudWatch alarms for errors
   - X-Ray tracing for performance
   - Custom business metrics

### Medium-term (Scalability)

4. **Caching Layer**
   - DynamoDB for response caching
   - TTL-based expiration
   - Cost savings on repeated prompts

5. **Request Queuing**
   - SQS for async processing
   - Handle traffic spikes
   - Dead-letter queue for failures

6. **Multi-Model Support**
   - Route to different models based on complexity
   - Cost/performance optimization

### Long-term (Advanced Features)

7. **Conversation State**
   - DynamoDB for session management
   - Multi-turn conversations
   - Context preservation

8. **Streaming Responses**
   - WebSocket API for streaming
   - Real-time token generation
   - Better UX for long responses

9. **Prompt Management**
   - Template library in S3
   - Version control for prompts
   - A/B testing framework

10. **Advanced Security**
    - WAF rules for DDoS protection
    - Secrets Manager for API keys
    - VPC endpoints for Bedrock (private connectivity)

## 🏗️ Design Tradeoffs

### Decisions Made

| Decision | Rationale | Tradeoff |
|----------|-----------|----------|
| **No authentication** | Simplifies implementation per spec | Security risk in production |
| **No caching** | Minimal scope, stateless | Higher costs, slower responses |
| **REST API (not WebSocket)** | Simpler, meets requirements | No streaming support |
| **Claude Haiku** | Low cost, fast inference | Less capable than Opus/Sonnet |
| **512 MB Lambda** | Balance cost/performance | May be oversized for simple prompts |
| **No VPC** | Simpler networking, faster deploys | Can't access private resources |
| **7-day log retention** | Balance cost/debugging needs | Older logs not available |

### Assumptions

1. **Traffic**: Low to moderate (<1000 req/day)
2. **Prompt Length**: Typically <1000 tokens
3. **Response Time**: <5 seconds acceptable
4. **Availability**: 99.9% sufficient (not mission-critical)
5. **Region**: Single region deployment
6. **Security**: Internal/demo use, not public production

## 🧪 Manual Testing

### Test Cases

```bash
# 1. Valid request
curl -X POST $API_ENDPOINT \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is 2+2?"}'

# 2. Missing prompt
curl -X POST $API_ENDPOINT \
  -H "Content-Type: application/json" \
  -d '{}'

# 3. Invalid JSON
curl -X POST $API_ENDPOINT \
  -H "Content-Type: application/json" \
  -d 'not json'

# 4. Long prompt
curl -X POST $API_ENDPOINT \
  -H "Content-Type: application/json" \
  -d '{"prompt": "'$(python3 -c "print('x'*10001)")'"}'

# 5. CORS preflight
curl -X OPTIONS $API_ENDPOINT \
  -H "Origin: http://example.com" \
  -H "Access-Control-Request-Method: POST"
```

## 📝 Development Workflow

### Local Development

```bash
# 1. Make changes to lambda/handler.py
# 2. Run tests
pytest tests/ -v

# 3. Run linting
flake8 lambda/

# 4. Security scan
bandit -r lambda/

# 5. Deploy to dev
cdk deploy --context mock_mode=true
```

### Cleanup

```bash
# Destroy stack
cd infrastructure
cdk destroy

# Remove CloudWatch logs manually if needed
aws logs delete-log-group --log-group-name /aws/lambda/ServerlessLlmStack-LlmInferenceFunction-xxx
```

## 🤝 Contributing

This is a technical assessment project. For production use:

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Run quality checks
5. Submit pull request

## 📄 License

This project is for assessment purposes. Modify as needed for your use case.

## 🔗 Resources

- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)
- [Amazon Bedrock Guide](https://docs.aws.amazon.com/bedrock/)
- [Lambda Best Practices](https://docs.aws.amazon.com/lambda/latest/dg/best-practices.html)
- [API Gateway Pricing](https://aws.amazon.com/api-gateway/pricing/)

## 📧 Support

For issues or questions about this implementation, please open a GitHub issue.

---

**Built with**: AWS CDK, Python 3.11, Amazon Bedrock (Claude 3 Haiku)  
**Deployment**: GitHub Actions CI/CD  
**Infrastructure**: 100% Infrastructure as Code
