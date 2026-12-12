"""Database connection and session management."""

import asyncio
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
_db_available: bool = True


async def init_db_pool() -> bool:
    """Initialise the DB pool. Never raises — logs and returns False on failure."""
    global _db_pool, _db_available
    if _db_pool is not None:
        return True

    last_error: Exception | None = None
    for attempt in range(3):
        try:
            _db_pool = await asyncpg.create_pool(
                settings.database_url,
                min_size=1,
                max_size=10,
                command_timeout=60,
                # PgBouncer (transaction pooling) does not support prepared
                # statements, so the client-side statement cache must be off.
                statement_cache_size=0,
            )
            logger.info("Database pool initialized")
            _db_available = True
            return True
        except Exception as e:
            last_error = e
            logger.warning(f"DB pool init attempt {attempt + 1}/3 failed: {e}")
            if attempt < 2:
                await asyncio.sleep(2)

    logger.error(f"Database pool unavailable: {last_error}")
    _db_available = False
    _db_pool = None
    return False


async def ensure_db_pool() -> asyncpg.Pool:
    """Ensure the pool exists, raising a clear error if the DB is unreachable."""
    global _db_pool
    if _db_pool is None:
        ok = await init_db_pool()
        if not ok or _db_pool is None:
            raise RuntimeError(
                "Database is unreachable. Check DATABASE_URL and Supabase pooler settings."
            )
    return _db_pool


async def close_db_pool() -> None:
    global _db_pool
    if _db_pool:
        await _db_pool.close()
        _db_pool = None
        logger.info("Database pool closed")


def db_available() -> bool:
    return _db_available


@asynccontextmanager
async def get_db_connection() -> AsyncGenerator[asyncpg.Connection, None]:
    pool = await ensure_db_pool()
    async with pool.acquire() as conn:
        yield conn


@asynccontextmanager
async def get_db_transaction() -> AsyncGenerator[asyncpg.Connection, None]:
    async with get_db_connection() as conn:
        async with conn.transaction():
            yield conn