# Architecture Documentation

## System Overview

The Serverless LLM API is a minimal, production-ready serverless application built on AWS that provides large language model inference capabilities through a single REST API endpoint.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              AWS Cloud                                   │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────┐    │
│  │                    API Gateway (REST API)                       │    │
│  │  Endpoint: POST /infer                                          │    │
│  │  - Rate Limiting: 10 req/s, burst 20                           │    │
│  │  - CORS Enabled                                                 │    │
│  │  - CloudWatch Logging                                           │    │
│  └─────────────────────┬──────────────────────────────────────────┘    │
│                        │                                                 │
│                        │ Proxy Integration                               │
│                        ▼                                                 │
│  ┌──────────────────────────────────────────────────────────────┐      │
│  │              Lambda Function (Python 3.11)                    │      │
│  │  ┌────────────────────────────────────────────────────────┐  │      │
│  │  │  handler.py                                             │  │      │
│  │  │  - Input Validation                                     │  │      │
│  │  │  - Prompt Processing                                    │  │      │
│  │  │  - Error Handling                                       │  │      │
│  │  │  - Mock Mode Support                                    │  │      │
│  │  └────────────────────┬───────────────────────────────────┘  │      │
│  │                       │                                        │      │
│  │                       │ boto3 SDK                              │      │
│  │                       ▼                                        │      │
│  │  ┌────────────────────────────────────────────────────────┐  │      │
│  │  │  Environment Variables                                  │  │      │
│  │  │  - MODEL_ID                                             │  │      │
│  │  │  - MOCK_MODE                                            │  │      │
│  │  │  - MAX_TOKENS                                           │  │      │
│  │  └────────────────────────────────────────────────────────┘  │      │
│  └────────────────────┬─────────────────────────────────────────┘      │
│                       │                                                  │
│                       │ IAM Role Assumption                              │
│                       ▼                                                  │
│  ┌──────────────────────────────────────────────────────────────┐      │
│  │               IAM Execution Role                              │      │
│  │  Permissions:                                                 │      │
│  │  ✓ logs:CreateLogGroup                                       │      │
│  │  ✓ logs:CreateLogStream                                      │      │
│  │  ✓ logs:PutLogEvents                                         │      │
│  │  ✓ bedrock:InvokeModel (specific model ARN only)            │      │
│  └────────────────────┬─────────────────────────────────────────┘      │
│                       │                                                  │
│         ┌─────────────┴─────────────┐                                   │
│         │                           │                                   │
│         ▼                           ▼                                   │
│  ┌─────────────┐          ┌──────────────────┐                         │
│  │ CloudWatch  │          │ Amazon Bedrock   │                         │
│  │    Logs     │          │                  │                         │
│  │             │          │  Claude 3 Haiku  │                         │
│  │ Retention:  │          │                  │                         │
│  │   7 days    │          │ On-demand pricing│                         │
│  └─────────────┘          └──────────────────┘                         │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘

                              ▲
                              │
                              │ HTTPS
                              │
                    ┌─────────┴─────────┐
                    │   Client/User     │
                    │  (Any HTTP Client)│
                    └───────────────────┘
```

## Request Flow

### Successful Request Flow

```
Client                API Gateway           Lambda              Bedrock
  │                       │                   │                   │
  │   POST /infer         │                   │                   │
  │  {prompt:"Hello"}     │                   │                   │
  ├──────────────────────>│                   │                   │
  │                       │                   │                   │
  │                       │  Invoke Lambda    │                   │
  │                       ├──────────────────>│                   │
  │                       │                   │                   │
  │                       │                   │ Validate Input    │
  │                       │                   │─────────┐         │
  │                       │                   │         │         │
  │                       │                   │<────────┘         │
  │                       │                   │                   │
  │                       │                   │ InvokeModel       │
  │                       │                   ├──────────────────>│
  │                       │                   │                   │
  │                       │                   │                   │ Process
  │                       │                   │                   │─────┐
  │                       │                   │                   │     │
  │                       │                   │   Response        │<────┘
  │                       │                   │<──────────────────┤
  │                       │                   │                   │
  │                       │                   │ Format Response   │
  │                       │                   │─────────┐         │
  │                       │                   │         │         │
  │                       │   Return JSON     │<────────┘         │
  │                       │<──────────────────┤                   │
  │                       │                   │                   │
  │   200 OK              │                   │                   │
  │  {response:"Hi!"}     │                   │                   │
  │<──────────────────────┤                   │                   │
  │                       │                   │                   │
```

### Error Flow (Invalid Request)

```
Client                API Gateway           Lambda              
  │                       │                   │                   
  │   POST /infer         │                   │                   
  │  {invalid}            │                   │                   
  ├──────────────────────>│                   │                   
  │                       │                   │                   
  │                       │  Invoke Lambda    │                   
  │                       ├──────────────────>│                   
  │                       │                   │                   
  │                       │                   │ Validate Input    
  │                       │                   │─────────┐         
  │                       │                   │         │         
  │                       │                   │ Invalid! 
  │                       │                   │<────────┘         
  │                       │                   │                   
  │                       │   400 Error       │                   
  │                       │<──────────────────┤                   
  │                       │                   │                   
  │   400 Bad Request     │                   │                   
  │  {error:"message"}    │                   │                   
  │<──────────────────────┤                   │                   
  │                       │                   │                   
```

## Component Details

### API Gateway

**Purpose**: Entry point for HTTP requests

**Configuration**:
- Type: REST API
- Stage: `prod`
- Endpoint: `POST /infer`
- Integration: Lambda Proxy
- CORS: Enabled for all origins
- Throttling: 10 req/s steady, 20 burst
- Logging: INFO level with data trace

**Why REST API vs HTTP API**:
- REST API chosen for CloudWatch integration features
- HTTP API would be cheaper but lacks detailed logging
- For assessment, transparency > cost optimization

### Lambda Function

**Purpose**: Execute business logic and call Bedrock

**Configuration**:
- Runtime: Python 3.11
- Memory: 512 MB
- Timeout: 30 seconds
- Handler: `handler.lambda_handler`

**Code Structure**:
```python
lambda/
├── handler.py          # Main entry point
└── requirements.txt    # boto3 dependency
```

**Key Functions**:
1. `lambda_handler()`: Entry point, orchestrates flow
2. `bedrock_inference()`: Calls Bedrock API
3. `mock_inference()`: Returns mock response
4. `error_response()`: Formats error responses

**Environment Variables**:
- `MODEL_ID`: Bedrock model identifier
- `MOCK_MODE`: Enable/disable mock responses
- `MAX_TOKENS`: Maximum output tokens (cost control)

### IAM Role

**Purpose**: Grant Lambda minimum required permissions

**Principle**: Least Privilege

**Permissions Breakdown**:

1. **CloudWatch Logs** (Managed Policy: `AWSLambdaBasicExecutionRole`)
   - `logs:CreateLogGroup`
   - `logs:CreateLogStream`
   - `logs:PutLogEvents`
   - **Why**: Essential for debugging and monitoring
   - **Risk**: Low - only writes to Lambda's own log group

2. **Bedrock InvokeModel** (Custom Inline Policy)
   - `bedrock:InvokeModel`
   - **Resource**: `arn:aws:bedrock:*:*:foundation-model/anthropic.claude-3-haiku-20240307-v1:0`
   - **Why**: Only permission needed for inference
   - **Risk**: Low - restricted to specific model
   - **Note**: Removed in mock mode

**What's NOT Included** (and why):
- ❌ S3: No storage requirement
- ❌ DynamoDB: No persistence requirement
- ❌ VPC: No private resources
- ❌ KMS: No encryption at rest
- ❌ Secrets Manager: No secrets needed
- ❌ Bedrock management APIs: Only inference needed

### Amazon Bedrock

**Model**: Claude 3 Haiku (`anthropic.claude-3-haiku-20240307-v1:0`)

**Why Claude 3 Haiku**:
- ✅ Cost-effective: $0.25/1M input tokens, $1.25/1M output tokens
- ✅ Fast: <2 second latency for typical prompts
- ✅ Capable: Handles most common use cases
- ✅ Available: Generally available in most regions

**Alternatives Considered**:
| Model | Cost (input/output) | When to Use |
|-------|---------------------|-------------|
| Claude Instant | Deprecated | N/A |
| Claude 3 Sonnet | $3/$15 per 1M tokens | Complex reasoning |
| Claude 3 Opus | $15/$75 per 1M tokens | Highest quality |
| Claude 3.5 Sonnet | $3/$15 per 1M tokens | Best Sonnet model |

**API Format**:
```json
{
  "anthropic_version": "bedrock-2023-05-31",
  "max_tokens": 512,
  "messages": [
    {"role": "user", "content": "prompt text"}
  ]
}
```

**Response Format**:
```json
{
  "content": [
    {"type": "text", "text": "response text"}
  ]
}
```

### CloudWatch Logs

**Purpose**: Centralized logging and debugging

**Configuration**:
- Log Group: `/aws/lambda/ServerlessLlmStack-LlmInferenceFunction-*`
- Retention: 7 days
- Format: JSON structured logs

**Log Types**:
- INFO: Normal operation
- ERROR: Exceptions and failures
- Invocation records from Lambda service

**Cost**: ~$0.50/GB ingested, ~$0.03/GB stored

## Infrastructure as Code

### CDK Stack Structure

```
infrastructure/
├── app.py                      # CDK app entry point
├── serverless_llm_stack.py    # Stack definition
├── requirements.txt            # CDK dependencies
└── cdk.json                    # CDK configuration
```

### Key CDK Constructs

1. **Lambda Function** (`aws_lambda.Function`)
   - Code: `lambda_.Code.from_asset("lambda")`
   - Automatic bundling of Python files

2. **API Gateway** (`aws_apigateway.RestApi`)
   - Lambda integration with proxy mode
   - Automatic CORS configuration

3. **IAM Role** (`aws_iam.Role`)
   - Service principal: `lambda.amazonaws.com`
   - Inline policies for Bedrock

4. **CloudFormation Outputs** (`CfnOutput`)
   - API Endpoint URL
   - Lambda Function Name
   - Model ID

## CI/CD Pipeline Architecture

```
GitHub Push
    │
    ▼
┌─────────────────────┐
│ GitHub Actions      │
│                     │
│ Trigger: Push/PR    │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Quality Checks      │
│ ┌─────────────────┐ │
│ │ Flake8 Lint     │ │
│ └─────────────────┘ │
│ ┌─────────────────┐ │
│ │ Bandit Security │ │
│ └─────────────────┘ │
│ ┌─────────────────┐ │
│ │ Pytest Tests    │ │
│ └─────────────────┘ │
└──────────┬──────────┘
           │
           ▼ (main only)
┌─────────────────────┐
│ Deploy              │
│ ┌─────────────────┐ │
│ │ AWS OIDC Auth   │ │
│ └─────────────────┘ │
│ ┌─────────────────┐ │
│ │ CDK Synth       │ │
│ └─────────────────┘ │
│ ┌─────────────────┐ │
│ │ CDK Deploy      │ │
│ └─────────────────┘ │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Integration Test    │
│ ┌─────────────────┐ │
│ │ Test API Call   │ │
│ └─────────────────┘ │
└─────────────────────┘
```

## Security Architecture

### Defense in Depth

1. **API Layer**
   - Rate limiting prevents abuse
   - CORS restricts browser access
   - HTTPS enforced

2. **Lambda Layer**
   - Input validation (length, type)
   - No code injection risks
   - Timeout prevents runaway costs

3. **IAM Layer**
   - Least privilege permissions
   - Resource-level restrictions
   - No cross-account access

4. **Network Layer**
   - No VPC (public API by design)
   - TLS 1.2+ enforced by API Gateway
   - AWS PrivateLink available for future

### Threat Model

| Threat | Mitigation | Residual Risk |
|--------|------------|---------------|
| DDoS | API Gateway throttling | Determined attacker could exhaust quota |
| Injection | Input validation, no SQL/commands | Very low |
| Cost abuse | Max tokens limit, throttling | User could incur $10-20 before noticed |
| Data leakage | No storage, ephemeral execution | Very low |
| Unauthorized access | None (per spec) | High - anyone can call API |

**Not Implemented** (future enhancements):
- Authentication/authorization
- WAF rules
- API key rotation
- Secrets encryption

## Cost Architecture

### Cost Breakdown (per 10,000 requests)

```
┌─────────────────────────────────────────┐
│          Monthly Cost Estimate          │
├─────────────────────────────────────────┤
│                                         │
│  API Gateway                            │
│  ▓▓░░░░░░░░░░░░░░░░░░   $0.04         │
│                                         │
│  Lambda Execution                       │
│  ▓░░░░░░░░░░░░░░░░░░░   $0.02         │
│                                         │
│  Bedrock Inference                      │
│  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓   $2.50         │
│                                         │
│  CloudWatch Logs                        │
│  ▓▓░░░░░░░░░░░░░░░░░░   $0.10         │
│                                         │
├─────────────────────────────────────────┤
│  Total:                    ~$2.66/month │
└─────────────────────────────────────────┘
```

### Cost Scaling

| Requests/Month | Estimated Cost |
|----------------|----------------|
| 1,000 | $0.30 |
| 10,000 | $2.66 |
| 100,000 | $26.60 |
| 1,000,000 | $266.00 |

**Note**: 95% of cost is Bedrock inference

## Scalability

### Current Limits

| Resource | Limit | Configurable |
|----------|-------|--------------|
| API Gateway RPS | 10 steady, 20 burst | Yes, via throttling |
| Lambda Concurrency | 1000 (account default) | Yes, reserved concurrency |
| Lambda Memory | 512 MB | Yes, up to 10 GB |
| Lambda Timeout | 30 seconds | Yes, up to 15 minutes |
| Bedrock Quota | Varies by model | Via quota increase |

### Horizontal Scaling

The architecture is inherently horizontally scalable:
- Lambda: Auto-scales to 1000+ concurrent executions
- API Gateway: Scales automatically
- Bedrock: Scales automatically (quota limits apply)

### Bottlenecks

1. **Bedrock Quota**: Primary constraint
   - Solution: Request quota increase
   - Solution: Implement queuing for burst traffic

2. **Cold Starts**: 1-2 second latency
   - Solution: Provisioned concurrency ($30/mo per instance)
   - Solution: Accept tradeoff for cost savings

3. **API Gateway Throttling**: Set to 10 RPS
   - Solution: Increase throttling limits
   - Solution: Use usage plans for per-client limits

## Monitoring & Observability

### Key Metrics

**API Gateway**:
- `Count`: Total requests
- `4XXError`: Client errors (validation failures)
- `5XXError`: Server errors (Lambda/Bedrock failures)
- `Latency`: End-to-end response time

**Lambda**:
- `Invocations`: Function invocations
- `Errors`: Unhandled exceptions
- `Duration`: Execution time
- `Throttles`: Concurrent execution limits hit

**Custom** (not implemented):
- Bedrock tokens consumed
- Cost per request
- Unique users
- Prompt categories

### Alerting Strategy (recommended)

```
┌──────────────────┐
│ CloudWatch Alarm │
├──────────────────┤
│ 4XX > 10% for 5m │ → Email/SNS
│ 5XX > 1% for 5m  │ → PagerDuty
│ Latency > 5s     │ → Email
│ Cost > $10/day   │ → Email
└──────────────────┘
```

## Disaster Recovery

### Current State

**RTO** (Recovery Time Objective): ~5 minutes
**RPO** (Recovery Point Objective): 0 (stateless)

### Recovery Scenarios

1. **Lambda Failure**
   - Detection: CloudWatch alarms
   - Recovery: Automatic retry by API Gateway
   - Mitigation: None needed (auto-scaling)

2. **API Gateway Failure**
   - Detection: Regional outage
   - Recovery: Redeploy to different region
   - Mitigation: Multi-region deployment (not implemented)

3. **Bedrock Outage**
   - Detection: 500 errors from Bedrock
   - Recovery: Enable mock mode
   - Mitigation: Multi-model fallback (not implemented)

4. **Complete Region Failure**
   - Detection: All services down
   - Recovery: Deploy to new region with CDK
   - Time: ~10 minutes

### Backup Strategy

**Infrastructure**: Version-controlled in Git
**Data**: None (stateless)
**Configuration**: In CDK code

Recovery procedure:
```bash
git clone <repo>
cd infrastructure
cdk deploy --region us-west-2  # Different region
```

## Performance Characteristics

### Latency Breakdown

```
Total Latency: 1500ms - 3000ms
├─ API Gateway:      10ms - 50ms
├─ Lambda Cold Start: 1000ms - 1500ms (first request)
├─ Lambda Warm:      5ms - 20ms (subsequent)
├─ Bedrock:          500ms - 1500ms (depends on output length)
└─ Network:          10ms - 50ms
```

### Optimization Opportunities

1. **Cold Starts** (current impact: 1-2s on first request)
   - Provisioned concurrency: -$30/mo
   - Smaller deployment package: Limited impact
   - Lambda SnapStart: Not available for Python

2. **Bedrock Latency** (current impact: 50-70% of total)
   - Use Claude Instant: Model deprecated
   - Reduce max_tokens: Linear reduction
   - Streaming: Not supported in this design

3. **Payload Size** (current impact: minimal)
   - Compress responses: Negligible benefit
   - Binary protocols: Not supported by API Gateway

## Comparison to Alternatives

### This Design vs. Alternatives

| Aspect | This Design | Alternative |
|--------|-------------|-------------|
| **Compute** | Lambda | ECS Fargate, EC2 |
| **API** | API Gateway REST | HTTP API, ALB, AppSync |
| **Model** | Bedrock | SageMaker, self-hosted |
| **IaC** | CDK | SAM, Terraform, CloudFormation |

**Why Lambda over ECS/EC2**:
- ✅ Zero ops
- ✅ Pay-per-request
- ✅ Auto-scaling
- ❌ Cold starts
- ❌ 15min timeout limit

**Why API Gateway over ALB**:
- ✅ Built-in throttling
- ✅ API management features
- ✅ CloudWatch integration
- ❌ Higher cost per request
- ❌ More complex

**Why Bedrock over SageMaker**:
- ✅ No model management
- ✅ Pay-per-token
- ✅ Instant availability
- ❌ Less model choice
- ❌ Less customization

**Why CDK over SAM/Terraform**:
- ✅ Type safety (Python)
- ✅ AWS-native
- ✅ L2 constructs
- ❌ Steeper learning curve
- ❌ AWS-only

## Future Architecture Evolution

### Phase 1: Production Hardening
```
Current                          Phase 1
┌────────────┐                  ┌────────────┐
│ API Gateway│                  │ API Gateway│
│            │                  │ + API Keys │
└─────┬──────┘                  └─────┬──────┘
      │                               │
      ▼                               ▼
┌────────────┐                  ┌────────────┐
│  Lambda    │                  │  Lambda    │
│            │                  │ + X-Ray    │
└─────┬──────┘                  └─────┬──────┘
      │                               │
      ▼                               ▼
┌────────────┐                  ┌────────────┐
│  Bedrock   │                  │  Bedrock   │
└────────────┘                  └────────────┘
                                      │
                                      ▼
                                ┌────────────┐
                                │ CloudWatch │
                                │  Alarms    │
                                └────────────┘
```

### Phase 2: Scalability
```
┌────────────┐     ┌──────────┐
│ API Gateway│────▶│   SQS    │
└────────────┘     └────┬─────┘
                        │
                        ▼
                   ┌─────────┐
                   │ Lambda  │
                   │(Consumer)│
                   └────┬────┘
                        │
                        ▼
                   ┌─────────┐
                   │ DynamoDB│
                   │ (Cache) │
                   └─────────┘
```

### Phase 3: Advanced Features
```
┌────────────┐
│  Route 53  │
└─────┬──────┘
      │
      ▼
┌────────────┐     ┌──────────┐
│    WAF     │     │ Cognito  │
└─────┬──────┘     └────┬─────┘
      │                 │
      ▼                 ▼
┌────────────┐     ┌──────────┐
│ API Gateway│────▶│ Lambda   │
└────────────┘     └────┬─────┘
                        │
                   ┌────┼────┐
                   │    │    │
                   ▼    ▼    ▼
              ┌────┐  ┌────┐ ┌────┐
              │DB  │  │S3  │ │SNS │
              └────┘  └────┘ └────┘
```

## Conclusion

This architecture demonstrates:
- ✅ **Simplicity**: Minimal components
- ✅ **Scalability**: Auto-scaling to 1000s of requests
- ✅ **Security**: Least-privilege IAM
- ✅ **Cost-effectiveness**: <$3 for 10K requests
- ✅ **Maintainability**: Infrastructure as Code
- ✅ **Observability**: CloudWatch integration

**Key Tradeoff**: Simplicity over features (per spec)
**Production Gap**: Authentication, caching, monitoring
