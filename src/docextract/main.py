import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from docextract.api import api_router
from docextract.core.config import get_settings
from docextract.core.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    settings = get_settings()
    setup_logging(settings.logging.log_level)
    logging.getLogger(__name__).info("App launched")
    yield


app = FastAPI(title="DocExtract", lifespan=lifespan)

app.include_router(api_router, prefix="/api")
