#!/usr/bin/env python3
"""
CDK Application Entry Point
"""
import aws_cdk as cdk
from serverless_llm_stack import ServerlessLlmStack


app = cdk.App()

ServerlessLlmStack(
    app,
    "ServerlessLlmStack",
    description="Serverless LLM Inference API using Amazon Bedrock"
)

app.synth()
