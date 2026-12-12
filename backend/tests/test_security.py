"""Unit tests for the JWT layer — no database or network required."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from app.core.security import get_user_id_from_token

SECRET = "test-secret-value-that-is-long-enough-to-hs256"


def _payload(claims: dict) -> dict:
    base = {
        "sub": "user-123",
        "role": "authenticated",
        "aud": "authenticated",
        "iat": int(datetime.now(UTC).timestamp()),
        "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
    }
    base.update(claims)
    return base


def _make_token(claims: dict, alg: str = "HS256", secret: str = SECRET) -> str:
    return jwt.encode(_payload(claims), secret, algorithm=alg)


def _make_es256_token(claims: dict, key) -> str:
    return jwt.encode(_payload(claims), key, algorithm="ES256")


class TestTokenVerification:
    def test_accepts_hs256_signed_with_project_secret(self, monkeypatch):
        """Legacy HS256 projects still verify when the secret is known."""
        from app.core.security import settings
        monkeypatch.setattr(settings, "supabase_jwt_secret", SECRET)
        assert get_user_id_from_token(_make_token({})) == "user-123"

    def test_rejects_hs256_signed_with_the_wrong_secret(self, monkeypatch):
        from app.core.security import settings
        monkeypatch.setattr(settings, "supabase_jwt_secret", SECRET)
        with pytest.raises(Exception):
            get_user_id_from_token(_make_token({}, secret="wrong-secret"))

    def test_rejects_es256_without_a_jwks_endpoint(self, monkeypatch):
        """An ES256 token cannot be verified offline; it must fail closed."""
        import app.core.security as sec
        monkeypatch.setattr(sec, "_get_jwks_client", lambda: None)
        key = ec.generate_private_key(ec.SECP256R1())
        token = _make_es256_token({}, key)
        with pytest.raises(Exception):
            get_user_id_from_token(token)

    def test_rejects_an_expired_token(self, monkeypatch):
        from app.core.security import settings
        monkeypatch.setattr(settings, "supabase_jwt_secret", SECRET)
        old = _make_token({"exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp())})
        with pytest.raises(Exception):
            get_user_id_from_token(old)

    def test_rejects_a_token_without_sub(self, monkeypatch):
        from app.core.security import settings
        monkeypatch.setattr(settings, "supabase_jwt_secret", SECRET)
        token = jwt.encode(
            {"aud": "authenticated",
             "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp())},
            SECRET, algorithm="HS256",
        )
        with pytest.raises(Exception):
            get_user_id_from_token(token)

    def test_wrong_audience_is_rejected(self, monkeypatch):
        from app.core.security import settings
        monkeypatch.setattr(settings, "supabase_jwt_secret", SECRET)
        token = _make_token({"aud": "someone-else"})
        with pytest.raises(Exception):
            get_user_id_from_token(token)

    def test_rejects_garbage(self):
        with pytest.raises(Exception):
            get_user_id_from_token("not-a-token-at-all")