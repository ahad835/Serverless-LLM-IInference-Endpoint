"""
Unit tests for Lambda handler
"""
import json
import os
import sys
import pytest
from unittest.mock import Mock, patch, MagicMock

# Add lambda directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lambda'))

import handler


class TestLambdaHandler:
    """Test suite for Lambda handler"""
    
    def test_valid_request_mock_mode(self):
        """Test valid request in mock mode"""
        os.environ['MOCK_MODE'] = 'true'
        
        event = {
            'body': json.dumps({'prompt': 'Hello, world!'})
        }
        context = Mock()
        
        response = handler.lambda_handler(event, context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert 'response' in body
        assert body['mock_mode'] is True
        assert 'MOCK MODE' in body['response']
    
    def test_missing_prompt(self):
        """Test request with missing prompt"""
        event = {
            'body': json.dumps({})
        }
        context = Mock()
        
        response = handler.lambda_handler(event, context)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body
        assert 'prompt' in body['error'].lower()
    
    def test_invalid_json(self):
        """Test request with invalid JSON"""
        event = {
            'body': 'not valid json'
        }
        context = Mock()
        
        response = handler.lambda_handler(event, context)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body
    
    def test_prompt_too_long(self):
        """Test request with prompt exceeding max length"""
        event = {
            'body': json.dumps({'prompt': 'x' * 10001})
        }
        context = Mock()
        
        response = handler.lambda_handler(event, context)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body
        assert 'maximum length' in body['error'].lower()
    
    def test_invalid_prompt_type(self):
        """Test request with non-string prompt"""
        event = {
            'body': json.dumps({'prompt': 123})
        }
        context = Mock()
        
        response = handler.lambda_handler(event, context)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body
    
    def test_mock_inference(self):
        """Test mock inference function"""
        prompt = "Test prompt"
        response = handler.mock_inference(prompt)
        
        assert isinstance(response, str)
        assert 'MOCK MODE' in response
        assert 'Test prompt' in response
    
    @patch('handler.BEDROCK_RUNTIME')
    def test_bedrock_inference_success(self, mock_bedrock):
        """Test successful Bedrock inference"""
        os.environ['MOCK_MODE'] = 'false'
        
        # Mock Bedrock response
        mock_response = {
            'body': MagicMock()
        }
        mock_response['body'].read.return_value = json.dumps({
            'content': [{'text': 'Test response from Bedrock'}]
        }).encode()
        mock_bedrock.invoke_model.return_value = mock_response
        
        event = {
            'body': json.dumps({'prompt': 'Test prompt'})
        }
        context = Mock()
        
        response = handler.lambda_handler(event, context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['response'] == 'Test response from Bedrock'
        assert body['mock_mode'] is False
    
    def test_error_response(self):
        """Test error response formatting"""
        response = handler.error_response(404, "Not found")
        
        assert response['statusCode'] == 404
        assert 'Content-Type' in response['headers']
        body = json.loads(response['body'])
        assert body['error'] == "Not found"
    
    def test_cors_headers(self):
        """Test CORS headers are present"""
        os.environ['MOCK_MODE'] = 'true'
        
        event = {
            'body': json.dumps({'prompt': 'Test'})
        }
        context = Mock()
        
        response = handler.lambda_handler(event, context)
        
        assert 'Access-Control-Allow-Origin' in response['headers']
        assert response['headers']['Access-Control-Allow-Origin'] == '*'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
