import time
import jwt
from django.conf import settings
from typing import Optional, Dict, Any


def create_service_jwt(subject: str, extra_claims: Optional[Dict[str, Any]] = None, ttl_seconds: Optional[int] = None) -> str:
    ttl = ttl_seconds or settings.SERVICE_JWT_TTL_SECONDS
    now = int(time.time())
    payload = {
        'sub': subject,
        'iat': now,
        'exp': now + ttl,
        'aud': settings.SERVICE_JWT_AUDIENCE,
        'iss': settings.SERVICE_JWT_ISSUER,
    }
    if extra_claims:
        payload.update(extra_claims)
    token = jwt.encode(payload, settings.SERVICE_JWT_SECRET, algorithm=settings.SERVICE_JWT_ALG)
    # PyJWT >=2 devuelve str
    return token


def decode_service_jwt(token: str) -> Dict[str, Any]:
    return jwt.decode(
        token,
        settings.SERVICE_JWT_SECRET,
        algorithms=[settings.SERVICE_JWT_ALG],
        audience=settings.SERVICE_JWT_AUDIENCE,
        issuer=settings.SERVICE_JWT_ISSUER,
    )
