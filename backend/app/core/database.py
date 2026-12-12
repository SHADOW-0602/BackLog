"""Database connection and session management."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator
import asyncpg
from supabase import create_client, Client

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Supabase client (for auth, storage, realtime)
_supabase_client: Client | None = None


def get_supabase() -> Client:
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = create_client(
            settings.supabase_url,
            settings.supabase_service_role_key,
        )
    return _supabase_client


# AsyncPG pool for direct database access (worker, complex queries)
_db_pool: asyncpg.Pool | None = None


async def init_db_pool() -> None:
    global _db_pool
    if _db_pool is None:
        _db_pool = await asyncpg.create_pool(
            settings.database_url,
            min_size=2,
            max_size=10,
            command_timeout=60,
        )
        logger.info("Database pool initialized")


async def close_db_pool() -> None:
    global _db_pool
    if _db_pool:
        await _db_pool.close()
        _db_pool = None
        logger.info("Database pool closed")


@asynccontextmanager
async def get_db_connection() -> AsyncGenerator[asyncpg.Connection, None]:
    if _db_pool is None:
        await init_db_pool()
    async with _db_pool.acquire() as conn:
        yield conn


@asynccontextmanager
async def get_db_transaction() -> AsyncGenerator[asyncpg.Connection, None]:
    async with get_db_connection() as conn:
        async with conn.transaction():
            yield conn