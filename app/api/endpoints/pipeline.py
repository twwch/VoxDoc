"""Pipeline parser endpoint - implements fallback parsing strategy"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends
from urllib.parse import urlparse

from app.config import get_settings
from app.core.services.pipeline_service import PipelineParserService
from app.core.parsers.factory import ParserFactory
from app.models.request import ParseRequest
from app.models.response import ParseResponse

logger = logging.getLogger(__name__)
router = APIRouter()


def get_pipeline_service():
    """Get pipeline parser service instance"""
    settings = get_settings()
    return PipelineParserService(settings.to_service_config())


@router.post(
    "/",
    response_model=ParseResponse,
    responses={
        400: {"description": "Bad request"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"}
    },
    summary="Parse document with pipeline strategy",
    description="""
    Parse a document using a pipeline strategy:
    1. For web pages: Use Crawl4AI directly
    2. For files: Try native parser → MinerU → TextIn
    
    The pipeline ensures maximum success rate by trying multiple parsers in sequence.
    """
)
async def parse_with_pipeline(
    request: ParseRequest,
    service: PipelineParserService = Depends(get_pipeline_service)
) -> ParseResponse:
    """
    Parse document with pipeline fallback strategy
    
    Args:
        request: Parse request with URL
        service: Pipeline parser service
        
    Returns:
        ParseResponse: Parsed document data or error response
    """
    try:
        logger.info(f"Pipeline parse request for: {request.url}")
        
        # Check if URL is a web page
        parsed_url = urlparse(str(request.url))
        is_web_page = _is_web_page_url(parsed_url.path)
        
        if is_web_page:
            logger.info("Detected web page URL, using Crawl4AI")
            # For web pages, use Crawl4AI directly
            result = await service.parse_web_page(request)
        else:
            logger.info("Detected file URL, using pipeline strategy")
            # For files, use pipeline strategy
            result = await service.parse_with_pipeline(request)
        
        # Return success response
        parser_used = result.document_metadata.parser_used
        pipeline_info = ""
        if result.document_metadata.custom_metadata:
            meta = result.document_metadata.custom_metadata
            if meta.get('pipeline_used'):
                tried = meta.get('parsers_tried', [])
                pipeline_info = f" (tried: {', '.join(tried)})"
        
        return ParseResponse.success(
            data=result,
            message=f"Successfully parsed using {parser_used}{pipeline_info}"
        )
        
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        return ParseResponse.error(str(e))
    except TimeoutError as e:
        logger.error(f"Timeout error: {e}")
        return ParseResponse.error(f"Parse timeout: {str(e)}")
    except Exception as e:
        logger.error(f"Pipeline parsing failed: {e}")
        return ParseResponse.error(f"Pipeline failed: {str(e)}")


def _is_web_page_url(path: str) -> bool:
    """
    Check if URL path indicates a web page (not a file download)
    
    Args:
        path: URL path
        
    Returns:
        bool: True if likely a web page
    """
    if not path:
        return True  # Root path is likely a web page
    
    # Dynamically get all supported file extensions
    settings = get_settings()
    config = settings.to_service_config()
    all_supported_extensions = ParserFactory.get_all_supported_extensions(config.get("parser_config"))
    
    # Exclude web-specific extensions as they should be handled by Crawl4AI
    web_extensions = {'.html', '.htm'}
    file_extensions = {ext for ext in all_supported_extensions if ext not in web_extensions}
    
    # Also add common archive formats that might not be in parser extensions
    file_extensions.update({'.zip', '.rar', '.tar', '.gz', '.7z', '.bz2'})
    
    path_lower = path.lower()
    for ext in file_extensions:
        if path_lower.endswith(ext):
            return False
    
    return True


@router.get(
    "/status",
    summary="Get pipeline status",
    description="Get the status of parsers in the pipeline"
)
async def get_pipeline_status(
    service: PipelineParserService = Depends(get_pipeline_service)
):
    """
    Get pipeline parser status
    
    Returns:
        Dict: Pipeline configuration and parser status
    """
    return {
        "pipeline_order": service.get_pipeline_order(),
        "parser_status": service.get_parser_status(),
        "description": "Pipeline tries parsers in order until one succeeds"
    }