"""API endpoints for supported formats"""

from typing import Dict, List
from fastapi import APIRouter

from app.core.parsers.factory import ParserFactory
from app.core.parsers.parser_config import ParserConfig
from app.config import get_settings

router = APIRouter()


@router.get("/supported-formats", response_model=Dict[str, List[str]])
async def get_supported_formats() -> Dict[str, List[str]]:
    """
    Get all supported file formats organized by parser
    
    Returns:
        Dict mapping parser names to lists of supported file extensions
    """
    # Get from centralized config which knows about all extensions
    parser_extension_map = ParserConfig.get_parser_extension_map()
    
    # Convert ParserType enum to string for API response
    result = {}
    for parser_type, extensions in parser_extension_map.items():
        result[str(parser_type)] = extensions
    
    return result


@router.get("/supported-extensions", response_model=List[str])
async def get_supported_extensions() -> List[str]:
    """
    Get a unified list of all supported file extensions
    
    Returns:
        List of all supported file extensions
    """
    # Get from centralized config
    return ParserConfig.get_all_supported_extensions()


@router.get("/available-parsers", response_model=List[str])
async def get_available_parsers() -> List[str]:
    """
    Get list of available parsers
    
    Returns:
        List of available parser names
    """
    settings = get_settings()
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    return ParserFactory.get_available_parsers(parser_config)