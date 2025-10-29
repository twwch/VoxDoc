"""Health check endpoints"""

from fastapi import APIRouter

from app.config import get_settings
from app.core.parsers.factory import ParserFactory
from app.models.response import HealthResponse

router = APIRouter()


@router.get("/", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint
    
    Returns:
        HealthResponse: Service health status
    """
    settings = get_settings()
    
    # Get parser config from settings
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    return HealthResponse(
        status="healthy",
        service="Document Parser Service",
        version=settings.VERSION,
        parsers=ParserFactory.get_parser_status(parser_config)
    )


@router.get("/ready")
async def readiness_check():
    """
    Readiness check endpoint
    
    Returns:
        Dict: Service readiness status
    """
    settings = get_settings()
    
    # Get parser config from settings
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    # Check if at least one parser is available
    parsers = ParserFactory.get_parser_status(parser_config)
    is_ready = any(parsers.values())
    
    return {
        "ready": is_ready,
        "available_parsers": sum(1 for v in parsers.values() if v),
        "total_parsers": len(parsers)
    }