"""Main API router"""

from fastapi import APIRouter

from app.api.endpoints import parser, health, pipeline, formats, tts

api_router = APIRouter()

# Include sub-routers
api_router.include_router(
    parser.router,
    prefix="/parse",
    tags=["Parser"]
)

api_router.include_router(
    pipeline.router,
    prefix="/parser/pipeline",
    tags=["Pipeline"]
)

api_router.include_router(
    health.router,
    prefix="/health",
    tags=["Health"]
)

api_router.include_router(
    formats.router,
    prefix="/formats",
    tags=["Formats"]
)

api_router.include_router(
    tts.router,
    prefix="/tts",
    tags=["TTS"]
)