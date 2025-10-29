#!/usr/bin/env python3
"""Test API health endpoint"""

import asyncio
import json
from app.api.endpoints.health import health_check, readiness_check


async def test_health():
    """Test health endpoints"""
    print("Testing health check endpoint...")
    
    # Test health check
    health = await health_check()
    print(f"\nHealth Status: {health.status}")
    print(f"Service: {health.service}")
    print(f"Version: {health.version}")
    print("\nParsers status:")
    for parser, available in health.parsers.items():
        status = "✅" if available else "❌"
        print(f"  {status} {parser}")
    
    # Test readiness
    ready = await readiness_check()
    print(f"\nReadiness: {'✅ Ready' if ready['ready'] else '❌ Not Ready'}")
    print(f"Available parsers: {ready['available_parsers']}/{ready['total_parsers']}")


if __name__ == "__main__":
    asyncio.run(test_health())