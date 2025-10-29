"""Main FastAPI application"""

import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.openapi.docs import get_swagger_ui_html, get_redoc_html
from fastapi.openapi.utils import get_openapi

from app.api import api_router
from app.config import get_settings
from app.core.parsers.factory import ParserFactory
from app.core.utils.warnings import suppress_warnings


# Configure logging
def setup_logging():
    """Setup application logging"""
    settings = get_settings()
    
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format=log_format
    )
    
    # Add file handler if specified
    if settings.LOG_FILE:
        file_handler = logging.FileHandler(settings.LOG_FILE)
        file_handler.setFormatter(logging.Formatter(log_format))
        logging.getLogger().addHandler(file_handler)


# Setup logging and suppress warnings
setup_logging()
suppress_warnings()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    settings = get_settings()
    logger.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    logger.info(f"API Documentation: http://{settings.API_HOST}:{settings.API_PORT}{settings.API_PREFIX}/docs")
    logger.info(f"Authentication: Username={settings.DOCS_USERNAME}, Password=[protected]")
    
    # Check available parsers
    parsers = ParserFactory.get_available_parsers()
    logger.info(f"Available parsers: {parsers}")
    
    if not parsers:
        logger.warning("No parsers available! Install parser dependencies.")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")


# Setup security for docs
security = HTTPBasic()

def verify_credentials(credentials: HTTPBasicCredentials = Depends(security)):
    """Verify credentials for API documentation access"""
    settings = get_settings()
    
    correct_username = secrets.compare_digest(
        credentials.username, settings.DOCS_USERNAME
    )
    correct_password = secrets.compare_digest(
        credentials.password, settings.DOCS_PASSWORD
    )
    
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


# Create FastAPI app
def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    settings = get_settings()
    
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.VERSION,
        description="Modular document parsing service supporting multiple parsers",
        lifespan=lifespan,
        debug=settings.DEBUG,
        docs_url=None,  # Disable default docs
        redoc_url=None,  # Disable default redoc
        openapi_url=None  # Disable default openapi.json
    )
    
    # Add CORS middleware
    origins = settings.CORS_ORIGINS.split(",") if settings.CORS_ORIGINS != "*" else ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add exception handlers
    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        return JSONResponse(
            status_code=400,
            content={"code": 1, "message": str(exc), "data": None}
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"code": 1, "message": "Internal server error", "data": None}
        )
    
    # Include API router
    app.include_router(api_router, prefix=settings.API_PREFIX)
    
    # Custom OpenAPI endpoint with authentication
    @app.get(f"{settings.API_PREFIX}/openapi.json", include_in_schema=False)
    async def get_open_api_endpoint(username: str = Depends(verify_credentials)):
        return get_openapi(
            title=settings.APP_NAME,
            version=settings.VERSION,
            description="Modular document parsing service supporting multiple parsers",
            routes=app.routes,
        )
    
    # Custom docs endpoint with authentication
    @app.get(f"{settings.API_PREFIX}/docs", include_in_schema=False)
    async def get_documentation(username: str = Depends(verify_credentials)):
        return get_swagger_ui_html(
            openapi_url=f"{settings.API_PREFIX}/openapi.json",
            title=f"{settings.APP_NAME} - Documentation"
        )
    
    # Custom redoc endpoint with authentication
    @app.get(f"{settings.API_PREFIX}/redoc", include_in_schema=False)
    async def get_redoc_documentation(username: str = Depends(verify_credentials)):
        return get_redoc_html(
            openapi_url=f"{settings.API_PREFIX}/openapi.json",
            title=f"{settings.APP_NAME} - ReDoc"
        )
    
    # Root endpoint
    @app.get(f"{settings.API_PREFIX}/")
    async def root():
        return {
            "service": settings.APP_NAME,
            "version": settings.VERSION,
            "docs": f"{settings.API_PREFIX}/docs",
            "redoc": f"{settings.API_PREFIX}/redoc",
            "health": f"{settings.API_PREFIX}/health",
            "note": "Documentation requires authentication"
        }
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    
    # Use workers for concurrent processing
    if settings.WORKERS > 1 and not settings.DEBUG:
        print(f"Starting with {settings.WORKERS} workers for concurrent processing")
        uvicorn.run(
            "app.main:app",
            host=settings.API_HOST,
            port=settings.API_PORT,
            workers=settings.WORKERS,
            log_level=settings.LOG_LEVEL.lower()
        )
    else:
        # Single worker mode (for development with reload)
        uvicorn.run(
            "app.main:app",
            host=settings.API_HOST,
            port=settings.API_PORT,
            reload=settings.DEBUG,
            log_level=settings.LOG_LEVEL.lower()
        )