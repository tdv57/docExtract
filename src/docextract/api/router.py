from fastapi import APIRouter

from src.docextract.api.endpoints import health_router

api_router = APIRouter()
api_router.include_router(health_router)
