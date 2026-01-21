#!/usr/bin/env python3
"""Test authentication with Bearer token"""

import requests

BASE_URL = "http://localhost:8000/api/1.0"

def test_with_bearer_token():
    """Test with Bearer token - should return 200 or 404 (not 401)"""
    print("Testing with Bearer token...")
    headers = {"Authorization": "Bearer test_token_12345"}
    response = requests.get(f"{BASE_URL}/users/me", headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:200]}")
    if response.status_code in [200, 404]:
        print("PASS: Got expected status code with Bearer token")
    else:
        print(f"FAIL: Got {response.status_code}, expected 200 or 404")
    print("-" * 50)

def test_without_token():
    """Test without token - should return 401"""
    print("Testing without token...")
    response = requests.get(f"{BASE_URL}/users/me")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:200]}")
    if response.status_code == 401:
        print("PASS: Got 401 without token")
    else:
        print(f"FAIL: Got {response.status_code}, expected 401")
    print("-" * 50)

def test_trace_method():
    """Test TRACE method - should return 405"""
    print("Testing TRACE method...")
    headers = {"Authorization": "Bearer test_token_12345"}
    response = requests.request("TRACE", f"{BASE_URL}/users/me", headers=headers)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 405:
        print("PASS: Got 405 for TRACE method")
    else:
        print(f"FAIL: Got {response.status_code}, expected 405")
    print("-" * 50)

if __name__ == "__main__":
    test_with_bearer_token()
    test_without_token()
    test_trace_method()
