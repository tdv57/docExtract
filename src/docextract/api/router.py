from fastapi import APIRouter

from docextract.api.endpoints import chat_router, health_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(chat_router)
