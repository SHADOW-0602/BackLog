"""JSON helpers shared by the AI providers.

DB rows come back from asyncpg as ``UUID`` / ``date`` / ``datetime`` objects,
which ``json.dumps`` cannot serialise. Everything sent to a provider goes
through :func:`dumps` so those become plain strings.
"""

import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID


def _default(obj: Any) -> str:
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return str(obj)
    return str(obj)


def dumps(obj: Any, **kwargs) -> str:
    return json.dumps(obj, default=_default, **kwargs)


def loads(text: str) -> Any:
    """Parse model output, tolerating ```json fences."""
    if not text:
        return {}
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1] if "\n" in cleaned else cleaned
        cleaned = cleaned.rsplit("```", 1)[0]
    return json.loads(cleaned)