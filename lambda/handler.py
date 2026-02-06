"""
Serverless LLM Inference Lambda Handler
Accepts text prompts and returns LLM responses via Amazon Bedrock
"""
import json
import os
import boto3
from typing import Dict, Any

# Initialize Bedrock client
BEDROCK_RUNTIME = boto3.client(
    service_name='bedrock-runtime',
    region_name=os.environ.get('AWS_REGION', 'us-east-1')
)

# Configuration
MODEL_ID = os.environ.get('MODEL_ID', 'anthropic.claude-3-haiku-20240307-v1:0')
MOCK_MODE = os.environ.get('MOCK_MODE', 'false').lower() == 'true'
MAX_TOKENS = int(os.environ.get('MAX_TOKENS', '512'))


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for LLM inference
    
    Args:
        event: API Gateway event containing the prompt
        context: Lambda context object
        
    Returns:
        API Gateway response with LLM output
    """
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        prompt = body.get('prompt', '')
        
        # Validate input
        if not prompt or not isinstance(prompt, str):
            return error_response(400, "Missing or invalid 'prompt' field")
        
        if len(prompt) > 10000:
            return error_response(400, "Prompt exceeds maximum length of 10000 characters")
        
        # Get LLM response
        if MOCK_MODE:
            response_text = mock_inference(prompt)
        else:
            response_text = bedrock_inference(prompt)
        
        # Return success response
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'response': response_text,
                'model': MODEL_ID if not MOCK_MODE else 'mock',
                'mock_mode': MOCK_MODE
            })
        }
        
    except json.JSONDecodeError:
        return error_response(400, "Invalid JSON in request body")
    except Exception as e:
        print(f"Error processing request: {str(e)}")
        return error_response(500, f"Internal server error: {str(e)}")


def bedrock_inference(prompt: str) -> str:
    """
    Call Amazon Bedrock for LLM inference
    
    Args:
        prompt: User's text prompt
        
    Returns:
        LLM response text
    """
    # Prepare request for Claude model
    request_body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": MAX_TOKENS,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }
    
    # Call Bedrock
    response = BEDROCK_RUNTIME.invoke_model(
        modelId=MODEL_ID,
        body=json.dumps(request_body)
    )
    
    # Parse response
    response_body = json.loads(response['body'].read())
    
    # Extract text from Claude's response format
    return response_body['content'][0]['text']


def mock_inference(prompt: str) -> str:
    """
    Mock inference for testing without Bedrock access
    
    Args:
        prompt: User's text prompt
        
    Returns:
        Mock response
    """
    return f"[MOCK MODE] Received your prompt: '{prompt[:50]}...' - In production, this would be processed by {MODEL_ID}"


def error_response(status_code: int, message: str) -> Dict[str, Any]:
    """
    Generate error response
    
    Args:
        status_code: HTTP status code
        message: Error message
        
    Returns:
        API Gateway error response
    """
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps({
            'error': message
        })
    }
