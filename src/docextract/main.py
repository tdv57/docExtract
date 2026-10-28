from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.docextract.api import api_router
from src.docextract.core.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    get_settings()
    yield


app = FastAPI(title="DocExtract", lifespan=lifespan)

app.include_router(api_router, prefix="/api")
