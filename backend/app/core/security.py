"""JWT authentication for Supabase access tokens.

Supabase projects created with the new key system sign access tokens with
**ES256 (asymmetric)** using a rotating signing key, published as JWKS at
`/auth/v1/.well-known/jwks.json`. Older projects use an HS256 shared secret.

Both are supported here: the token's header `alg` decides which verifier runs.
"""

import logging
from functools import lru_cache
from typing import Any, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)

JWKS_URL = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
AUDIENCE = "authenticated"

_jwks_client: Optional[Any] = None


@lru_cache(maxsize=1)
def _get_jwks_client():
    """Cached JWKS client (keeps signing keys locally, refreshes on cache miss)."""
    global _jwks_client
    if _jwks_client is None:
        try:
            from jwt import PyJWKClient

            _jwks_client = PyJWKClient(JWKS_URL, cache_keys=True)
        except Exception as e:  # pragma: no cover - network/env issues
            logger.warning(f"JWKS client unavailable: {e}")
            _jwks_client = False  # sentinel: don't retry every request
    return _jwks_client or None


def _decode(token: str) -> dict:
    """Verify and decode a Supabase access token."""
    header = jwt.get_unverified_header(token)
    alg = header.get("alg", "HS256")

    if alg.upper().startswith("ES"):
        client = _get_jwks_client()
        if client is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token verification unavailable",
                headers={"WWW-Authenticate": "Bearer"},
            )
        signing_key = client.get_signing_key_from_jwt(token).key
        return jwt.decode(
            token,
            signing_key,
            algorithms=["ES256", "ES384", "ES512"],
            audience=AUDIENCE,
            leeway=300,  # tolerate clock skew between issuer and this host
            options={"verify_iss": False},
        )

    # Legacy HS256 projects
    return jwt.decode(
        token,
        settings.supabase_jwt_secret,
        algorithms=["HS256", "HS384", "HS512"],
        audience=AUDIENCE,
        leeway=300,
        options={"verify_iss": False},
    )


def get_user_id_from_token(token: str) -> str:
    try:
        payload = _decode(token)
    except jwt.ExpiredSignatureError:
        logger.info("JWT expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"JWT decode error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return str(user_id)


async def get_current_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> str:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return get_user_id_from_token(credentials.credentials)


async def get_optional_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[str]:
    if not credentials:
        return None
    try:
        return get_user_id_from_token(credentials.credentials)
    except HTTPException:
        return None