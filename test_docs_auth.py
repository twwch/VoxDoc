#!/usr/bin/env python
"""Test API documentation authentication and prefix"""

import requests
from requests.auth import HTTPBasicAuth

def test_docs_authentication():
    """Test that documentation endpoints require authentication"""
    
    # Test URLs with API prefix
    base_url = "http://localhost:8000"
    api_prefix = "/api/docs/v1"
    
    docs_urls = [
        f"{base_url}{api_prefix}/docs",
        f"{base_url}{api_prefix}/redoc",
        f"{base_url}{api_prefix}/openapi.json"
    ]
    
    print("=" * 60)
    print("Testing API Documentation Authentication")
    print("=" * 60)
    
    # Test without authentication (should fail)
    print("\n1. Testing without authentication (should fail):")
    for url in docs_urls:
        try:
            response = requests.get(url, timeout=5)
            print(f"   {url}")
            print(f"     Status: {response.status_code} {'❌ FAIL - No auth required!' if response.status_code == 200 else '✓ OK - Auth required'}")
        except requests.exceptions.ConnectionError:
            print(f"   {url}")
            print(f"     Status: Connection error - Server may not be running")
        except Exception as e:
            print(f"   {url}")
            print(f"     Error: {e}")
    
    # Test with wrong credentials (should fail)
    print("\n2. Testing with wrong credentials (should fail):")
    for url in docs_urls:
        try:
            response = requests.get(
                url, 
                auth=HTTPBasicAuth('wrong', 'credentials'),
                timeout=5
            )
            print(f"   {url}")
            print(f"     Status: {response.status_code} {'❌ FAIL - Wrong auth accepted!' if response.status_code == 200 else '✓ OK - Auth rejected'}")
        except requests.exceptions.ConnectionError:
            print(f"   {url}")
            print(f"     Status: Connection error - Server may not be running")
        except Exception as e:
            print(f"   {url}")
            print(f"     Error: {e}")
    
    # Test with correct credentials (should succeed)
    print("\n3. Testing with correct credentials (should succeed):")
    for url in docs_urls:
        try:
            response = requests.get(
                url,
                auth=HTTPBasicAuth('iweaver', 'iweaverG5Tr#@2015'),
                timeout=5
            )
            print(f"   {url}")
            print(f"     Status: {response.status_code} {'✓ OK - Auth successful' if response.status_code == 200 else '❌ FAIL - Auth failed'}")
            if response.status_code == 200:
                if 'openapi.json' in url:
                    print(f"     Content-Type: {response.headers.get('content-type', 'N/A')}")
                    print(f"     Response contains OpenAPI spec: {'openapi' in response.text}")
                else:
                    print(f"     Content-Type: {response.headers.get('content-type', 'N/A')}")
                    print(f"     Response contains HTML: {'<!DOCTYPE html>' in response.text}")
        except requests.exceptions.ConnectionError:
            print(f"   {url}")
            print(f"     Status: Connection error - Server may not be running")
        except Exception as e:
            print(f"   {url}")
            print(f"     Error: {e}")
    
    # Test root endpoint (should not require auth)
    print("\n4. Testing root endpoint (should not require auth):")
    try:
        response = requests.get(base_url, timeout=5)
        print(f"   {base_url}")
        print(f"     Status: {response.status_code} {'✓ OK - No auth required' if response.status_code == 200 else '❌ FAIL'}")
        if response.status_code == 200:
            data = response.json()
            print(f"     Service: {data.get('service', 'N/A')}")
            print(f"     Docs URL: {data.get('docs', 'N/A')}")
            print(f"     Note: {data.get('note', 'N/A')}")
    except requests.exceptions.ConnectionError:
        print(f"   {base_url}")
        print(f"     Status: Connection error - Server may not be running")
    except Exception as e:
        print(f"   {base_url}")
        print(f"     Error: {e}")
    
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"✓ API Prefix configured: {api_prefix}")
    print(f"✓ Documentation URL: {base_url}{api_prefix}/docs")
    print(f"✓ Authentication: username='iweaver', password='iweaverG5Tr#@2015'")
    print(f"✓ Access URL: http://172.34.1.11:8001{api_prefix}/docs")

if __name__ == "__main__":
    test_docs_authentication()