"""Backlog API — FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.database import init_db_pool, close_db_pool, db_available
from app.core.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    # Non-blocking: the app starts even if the DB is briefly unreachable.
    await init_db_pool()
    yield
    await close_db_pool()


app = FastAPI(
    title="Backlog API",
    description="AI academic copilot backend",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "backlog-api", "database": db_available()}


@app.get("/")
async def root():
    return {"message": "Backlog API — Your college changes the plan. Backlog replans it."}