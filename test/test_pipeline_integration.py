#!/usr/bin/env python3
"""Integration test for pipeline API endpoint"""

import json
from fastapi.testclient import TestClient
from app.main import app

# Create test client
client = TestClient(app)


def test_pipeline_status():
    """Test pipeline status endpoint"""
    print("\n📊 Testing Pipeline Status Endpoint")
    print("-" * 40)
    
    response = client.get("/api/docs/v1/pipeline/status")
    
    print(f"Status Code: {response.status_code}")
    assert response.status_code == 200
    
    data = response.json()
    print(f"Pipeline Order: {json.dumps(data.get('pipeline_order', {}), indent=2)}")
    print(f"Parser Status: {json.dumps(data.get('parser_status', {}), indent=2)}")
    
    assert "pipeline_order" in data
    assert "parser_status" in data
    assert "description" in data
    
    print("✅ Pipeline status endpoint working")


def test_pipeline_parse_invalid_url():
    """Test pipeline with invalid URL"""
    print("\n🧪 Testing Pipeline with Invalid URL")
    print("-" * 40)
    
    response = client.post(
        "/api/docs/v1/pipeline/",
        json={"url": "not-a-valid-url"}
    )
    
    # Should return 422 for validation error
    print(f"Status Code: {response.status_code}")
    assert response.status_code == 422
    
    print("✅ Validation working correctly")


def test_health_check():
    """Test health check includes parsers"""
    print("\n🏥 Testing Health Check")
    print("-" * 40)
    
    response = client.get("/api/docs/v1/health/")
    
    print(f"Status Code: {response.status_code}")
    assert response.status_code == 200
    
    data = response.json()
    print(f"Service: {data.get('service')}")
    print(f"Status: {data.get('status')}")
    print(f"Parsers Available: {len([p for p in data.get('parsers', {}).values() if p])}")
    
    assert data.get("status") == "healthy"
    assert "parsers" in data
    
    print("✅ Health check working")


def test_all_endpoints():
    """Test all endpoints are accessible"""
    print("\n🔍 Testing All Endpoints")
    print("-" * 40)
    
    endpoints_to_test = [
        ("GET", "/api/docs/v1/health/"),
        ("GET", "/api/docs/v1/health/ready"),
        ("GET", "/api/docs/v1/parse/parsers"),
        ("GET", "/api/docs/v1/pipeline/status"),
    ]
    
    for method, path in endpoints_to_test:
        if method == "GET":
            response = client.get(path)
        else:
            response = client.post(path)
        
        status = "✅" if response.status_code in [200, 422] else "❌"
        print(f"{status} {method:5} {path:30} → {response.status_code}")
        
        assert response.status_code in [200, 422], f"Unexpected status for {path}"
    
    print("\n✅ All endpoints accessible")


if __name__ == "__main__":
    print("=" * 50)
    print("PIPELINE API INTEGRATION TEST")
    print("=" * 50)
    
    try:
        test_health_check()
        test_pipeline_status()
        test_pipeline_parse_invalid_url()
        test_all_endpoints()
        
        print("\n" + "=" * 50)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 50)
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        exit(1)