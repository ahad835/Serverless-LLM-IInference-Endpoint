#!/usr/bin/env python3
"""
Test script for deployed API endpoint
Usage: python test_api.py <API_ENDPOINT>
"""
import sys
import json
import requests


def test_api(endpoint: str):
    """Test the deployed API with various scenarios"""
    
    print(f"Testing API: {endpoint}\n")
    print("=" * 60)
    
    # Test 1: Valid request
    print("\n1. Testing valid request...")
    response = requests.post(
        endpoint,
        json={"prompt": "What is the capital of France? Answer in one word."},
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 200, "Expected 200 status"
    assert "response" in response.json(), "Expected 'response' field"
    
    # Test 2: Missing prompt
    print("\n2. Testing missing prompt...")
    response = requests.post(
        endpoint,
        json={},
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 400, "Expected 400 status"
    
    # Test 3: Invalid JSON
    print("\n3. Testing invalid JSON...")
    response = requests.post(
        endpoint,
        data="not valid json",
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 400, "Expected 400 status"
    
    # Test 4: Empty prompt
    print("\n4. Testing empty prompt...")
    response = requests.post(
        endpoint,
        json={"prompt": ""},
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 400, "Expected 400 status"
    
    # Test 5: CORS headers
    print("\n5. Testing CORS headers...")
    response = requests.options(endpoint)
    print(f"Status: {response.status_code}")
    print(f"CORS Headers: {dict(response.headers)}")
    
    print("\n" + "=" * 60)
    print("✅ All tests passed!")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python test_api.py <API_ENDPOINT>")
        print("Example: python test_api.py https://abc123.execute-api.us-east-1.amazonaws.com/prod/infer")
        sys.exit(1)
    
    endpoint = sys.argv[1]
    
    try:
        test_api(endpoint)
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
