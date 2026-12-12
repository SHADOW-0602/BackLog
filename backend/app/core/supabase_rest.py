"""Minimal Supabase client over the REST/Auth/Storage HTTP APIs.

Why not supabase-py?  This project uses Supabase's new API-key format
(`sb_publishable_…` / `sb_secret_…`), which are opaque tokens rather than JWTs.
supabase-py validates the key as a JWT at construction time and rejects them.

This shim sends the key in the `apikey` header (as the new format requires) and
implements only the handful of calls Backlog actually makes.
"""

from typing import Any, Optional

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class APIError(Exception):
    def __init__(self, message: str, status: int = 0, payload: Any = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.payload = payload


class Result:
    """Mimics the shape of a supabase-py response (`.data`)."""

    def __init__(self, data: Any):
        self.data = data


class _QueryBuilder:
    def __init__(self, client: "SupabaseRest", table: str):
        self._c = client
        self._table = table
        self._method = "GET"
        self._select = "*"
        self._filters: list[tuple[str, str]] = []
        self._order: Optional[tuple[str, bool]] = None
        self._limit: Optional[int] = None
        self._range: Optional[tuple[int, int]] = None
        self._want_count = False
        self._body: Any = None

    def select(self, columns: str = "*", count: Optional[str] = None) -> "_QueryBuilder":
        self._method = "GET"
        self._select = columns
        self._want_count = bool(count)
        return self

    def insert(self, rows: Any) -> "_QueryBuilder":
        self._method = "POST"
        self._body = rows
        self._select = "*"
        return self

    def update(self, data: dict) -> "_QueryBuilder":
        self._method = "PATCH"
        self._body = data
        return self

    def delete(self) -> "_QueryBuilder":
        self._method = "DELETE"
        return self

    def eq(self, column: str, value: Any) -> "_QueryBuilder":
        self._filters.append((column, f"eq.{value}"))
        return self

    def in_(self, column: str, values: list) -> "_QueryBuilder":
        self._filters.append((column, f"in.({','.join(str(v) for v in values)})"))
        return self

    def order(self, column: str, desc: bool = False) -> "_QueryBuilder":
        self._order = (column, desc)
        return self

    def limit(self, n: int) -> "_QueryBuilder":
        self._limit = n
        return self

    def range(self, start: int, end: int) -> "_QueryBuilder":
        self._range = (start, end)
        return self

    def single(self) -> "_QueryBuilder":
        self._limit = 1
        return self

    def _params(self) -> dict:
        params: dict[str, Any] = {}
        if self._method == "GET":
            params["select"] = self._select
        for col, val in self._filters:
            params[col] = val
        if self._order:
            col, desc = self._order
            params["order"] = f"{col}.{'desc' if desc else 'asc'}"
        if self._limit:
            params["limit"] = self._limit
        if self._range:
            start, end = self._range
            params["offset"] = start
            params["limit"] = end - start + 1
        return params

    async def execute(self) -> Result:
        return await self._c._request(self._method, self._table, self._params(), self._body)

    # Allow sync callers (FastAPI endpoints currently `await` these)
    def __await__(self):
        return self.execute().__await__()


class _TableQuery(_QueryBuilder):
    pass


class _StorageBucket:
    def __init__(self, client: "SupabaseRest", bucket: str):
        self._c = client
        self._bucket = bucket

    def _url(self, path: str) -> str:
        # path is "<user>/<file>"; keep the leading slash out of the bucket segment
        return f"{self._c.storage_url}/object/{self._bucket}/{path.lstrip('/')}"

    async def upload(self, path: str, content: bytes, options: Optional[dict] = None) -> dict:
        await self._c._raw(
            "POST",
            self._url(path),
            content=content,
            headers={
                "content-type": (options or {}).get("content-type", "application/octet-stream"),
                "x-upsert": "true",
            },
        )
        return {"Key": path}

    async def download(self, path: str) -> bytes:
        r = await self._c._raw("GET", self._url(path))
        return r.content


class _Storage:
    def __init__(self, client: "SupabaseRest"):
        self._c = client

    def from_(self, bucket: str) -> _StorageBucket:
        return _StorageBucket(self._c, bucket)


class _AdminAuth:
    def __init__(self, client: "SupabaseRest"):
        self._c = client

    async def create_user(self, attrs: dict) -> Any:
        r = await self._c._auth_request("POST", "/admin/users", attrs)
        return r.get("user", r)


class _Auth:
    def __init__(self, client: "SupabaseRest"):
        self._c = client
        self.admin = _AdminAuth(client)

    async def sign_in_with_password(self, attrs: dict) -> Any:
        r = await self._c._auth_request(
            "POST",
            "/token?grant_type=password",
            {"email": attrs["email"], "password": attrs["password"]},
        )
        return r

    async def sign_out(self) -> None:  # stateless JWTs — nothing to revoke client-side
        return None


class SupabaseRest:
    """Async Supabase client over HTTP with the new API-key format."""

    def __init__(self, url: Optional[str] = None, key: Optional[str] = None):
        self.url = (url or settings.supabase_url).rstrip("/")
        self.key = key or settings.supabase_service_role_key
        self.rest_url = f"{self.url}/rest/v1"
        self.auth_url = f"{self.url}/auth/v1"
        self.storage_url = f"{self.url}/storage/v1"
        self._client: Optional[httpx.AsyncClient] = None
        self.storage = _Storage(self)
        self.auth = _Auth(self)

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=60.0)
        return self._client

    def table(self, name: str) -> _TableQuery:
        return _TableQuery(self, name)

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    # -- internals ----------------------------------------------------------

    async def _raw(self, method: str, url: str, **kw) -> httpx.Response:
        headers = {"apikey": self.key, "Authorization": f"Bearer {self.key}"}
        extra = kw.pop("headers", None) or {}
        headers.update(extra)
        r = await self.client.request(method, url, headers=headers, **kw)
        if r.status_code >= 400:
            try:
                payload = r.json()
                msg = payload.get("message") or payload.get("error") or r.text
            except Exception:
                payload, msg = None, r.text
            raise APIError(msg, r.status_code, payload)
        return r

    async def _request(
        self,
        method: str,
        resource: str,
        params: Optional[dict] = None,
        body: Any = None,
        headers: Optional[dict] = None,
        raw: Optional[bytes] = None,
    ) -> Result:
        # PostgREST needs an explicit Prefer header to return the written rows.
        hdrs = dict(headers or {})
        if method in ("POST", "PATCH"):
            hdrs.setdefault("Prefer", "return=representation")

        r = await self._raw(
            method,
            f"{self.rest_url}/{resource}",
            params=params,
            json=body if body is not None else None,
            content=raw,
            headers=hdrs,
        )
        if method == "DELETE":
            return Result(None)
        if r.status_code == 204 or not r.text.strip():
            return Result(None)
        try:
            data = r.json()
        except Exception:
            data = None
        return Result(data)

    async def _auth_request(self, method: str, path: str, body: Any) -> dict:
        r = await self._raw(
            method,
            f"{self.auth_url}{path}",
            json=body,
            headers={"Content-Type": "application/json"},
        )
        return r.json()


_client: Optional[SupabaseRest] = None


def get_supabase() -> SupabaseRest:
    global _client
    if _client is None:
        _client = SupabaseRest()
    return _client