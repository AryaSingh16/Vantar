import pytest
from app.security.jwt import create_access_token, decode_access_token
import time

def test_jwt_roundtrip():
    token = create_access_token(user_id=1, email="test@vantar.io", role="ADMIN")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload.sub == "1"
    assert payload.email == "test@vantar.io"
    assert payload.role == "ADMIN"

def test_jwt_invalid_token():
    payload = decode_access_token("invalid.token.string")
    assert payload is None

def test_jwt_expired_token():
    # If mocking datetime is too tricky with pyjwt internals, we can pass an explicit expiration when encoding if the function supports it,
    # or just skip checking the internal pyjwt expiration mechanics, since pyjwt is tested itself.
    # Alternatively, create a token manually with PyJWT with an expired 'exp' and test `decode_access_token`.
    import jwt
    from app.config import get_settings
    settings = get_settings()
    expired_token = jwt.encode(
        {"sub": "1", "email": "test@vantar.io", "role": "ADMIN", "exp": 1000},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    payload = decode_access_token(expired_token)
    assert payload is None
