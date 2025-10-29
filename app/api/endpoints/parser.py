"""Parser API endpoints"""

import logging

from fastapi import APIRouter, BackgroundTasks, Depends

from app.config import get_settings
from app.core.services import ParserService
from app.models.request import ParseRequest
from app.models.response import ParseResponse

logger = logging.getLogger(__name__)
router = APIRouter()

# Service instance (could be dependency injected)
_parser_service = None


def get_parser_service() -> ParserService:
    """Get parser service instance"""
    global _parser_service
    if _parser_service is None:
        settings = get_settings()
        _parser_service = ParserService(settings.to_service_config())
    return _parser_service


@router.post("/", response_model=ParseResponse)
async def parse_document(
    request: ParseRequest,
    background_tasks: BackgroundTasks,
    service: ParserService = Depends(get_parser_service)
):
    """
    Parse a document from URL
    
    Args:
        request: Parse request with URL and options
        background_tasks: FastAPI background tasks
        service: Parser service instance
        
    Returns:
        ParseResponse: Parsed document or error
    """
    try:
        logger.info(f"Parsing request for: {request.url}")
        
        # Parse document
        document = await service.parse_from_url(request)
        
        # Return success response
        return ParseResponse.success(
            data=document,
            message=f"Successfully parsed document using {document.document_metadata.parser_used}"
        )
        
    except TimeoutError as e:
        logger.error(f"Timeout error: {str(e)}")
        return ParseResponse.error(f"Parse timeout: {str(e)}")
        
    except ValueError as e:
        logger.error(f"Value error: {str(e)}")
        return ParseResponse.error(str(e))
        
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return ParseResponse.error(f"Parse failed: {str(e)}")


@router.get("/parsers")
async def get_available_parsers(
    service: ParserService = Depends(get_parser_service)
):
    """
    Get list of available parsers
    
    Returns:
        Dict: Available parsers and their status
    """
    return {
        "parsers": service.get_available_parsers()
    }