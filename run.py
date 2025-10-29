#!/usr/bin/env python3
"""Run the Document Parser Service"""

import sys
import os

# Add app directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    from app.main import app
    from app.config import get_settings
    import uvicorn
    
    settings = get_settings()
    
    print(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    print(f"API will be available at http://{settings.API_HOST}:{settings.API_PORT}")
    print(f"Documentation at http://{settings.API_HOST}:{settings.API_PORT}{settings.API_PREFIX}/docs")
    print(f"Authentication required - Username: {settings.DOCS_USERNAME}, Password: [protected]")
    
    # Use workers for concurrent processing
    # Note: reload doesn't work with multiple workers
    if settings.WORKERS > 1 and not settings.DEBUG:
        print(f"Running with {settings.WORKERS} workers for concurrent processing")
        uvicorn.run(
            "app.main:app",  # Use string import for multi-worker
            host=settings.API_HOST,
            port=settings.API_PORT,
            workers=settings.WORKERS,
            log_level=settings.LOG_LEVEL.lower()
        )
    else:
        # Single worker mode (for development with reload)
        if settings.DEBUG:
            print(f"Running in DEBUG mode with single worker (reload enabled)")
        else:
            print(f"Running with single worker")
        uvicorn.run(
            app,
            host=settings.API_HOST,
            port=settings.API_PORT,
            reload=settings.DEBUG,
            log_level=settings.LOG_LEVEL.lower()
        )