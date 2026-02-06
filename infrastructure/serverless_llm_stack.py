"""
AWS CDK Infrastructure Stack for Serverless LLM API
Deploys Lambda function with API Gateway and minimal IAM permissions
"""
from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    aws_lambda as lambda_,
    aws_apigateway as apigw,
    aws_iam as iam,
    aws_logs as logs,
)
from constructs import Construct


class ServerlessLlmStack(Stack):
    """CDK Stack for serverless LLM inference endpoint"""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Environment configuration
        model_id = self.node.try_get_context("model_id") or "anthropic.claude-3-haiku-20240307-v1:0"
        mock_mode = self.node.try_get_context("mock_mode") or "false"
        
        # IAM Role for Lambda with minimal permissions
        lambda_role = iam.Role(
            self,
            "LlmLambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="Role for LLM inference Lambda function",
            managed_policies=[
                # Basic Lambda execution (CloudWatch Logs)
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                )
            ]
        )
        
        # Add Bedrock permissions only if not in mock mode
        if mock_mode.lower() != "true":
            lambda_role.add_to_policy(
                iam.PolicyStatement(
                    effect=iam.Effect.ALLOW,
                    actions=[
                        "bedrock:InvokeModel"
                    ],
                    resources=[
                        # Restrict to specific model
                        f"arn:aws:bedrock:{self.region}::foundation-model/{model_id}"
                    ]
                )
            )
        
        # Lambda Function
        llm_lambda = lambda_.Function(
            self,
            "LlmInferenceFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset("lambda"),
            role=lambda_role,
            timeout=Duration.seconds(30),
            memory_size=512,
            environment={
                "MODEL_ID": model_id,
                "MOCK_MODE": mock_mode,
                "MAX_TOKENS": "512"
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
            description="Serverless LLM inference endpoint using Amazon Bedrock"
        )
        
        # API Gateway REST API
        api = apigw.RestApi(
            self,
            "LlmApi",
            rest_api_name="Serverless LLM API",
            description="API for LLM inference using Amazon Bedrock",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                throttling_rate_limit=10,
                throttling_burst_limit=20,
                logging_level=apigw.MethodLoggingLevel.INFO,
                data_trace_enabled=True,
                metrics_enabled=True
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=["POST", "OPTIONS"],
                allow_headers=["Content-Type"]
            )
        )
        
        # Lambda integration
        lambda_integration = apigw.LambdaIntegration(
            llm_lambda,
            proxy=True,
            integration_responses=[
                apigw.IntegrationResponse(status_code="200")
            ]
        )
        
        # POST /infer endpoint
        infer_resource = api.root.add_resource("infer")
        infer_resource.add_method(
            "POST",
            lambda_integration,
            method_responses=[
                apigw.MethodResponse(status_code="200"),
                apigw.MethodResponse(status_code="400"),
                apigw.MethodResponse(status_code="500")
            ]
        )
        
        # Outputs
        CfnOutput(
            self,
            "ApiEndpoint",
            value=f"{api.url}infer",
            description="LLM Inference API Endpoint"
        )
        
        CfnOutput(
            self,
            "LambdaFunctionName",
            value=llm_lambda.function_name,
            description="Lambda Function Name"
        )
        
        CfnOutput(
            self,
            "ModelId",
            value=model_id,
            description="Bedrock Model ID"
        )
