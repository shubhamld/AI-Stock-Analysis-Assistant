from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request
from jose import jwt, JWTError


def get_user_id(request: Request) -> str:
    try:
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            from app.config import settings
            payload = jwt.decode(auth[7:], settings.jwt_secret, algorithms=["HS256"])
            return payload["sub"]
    except JWTError:
        pass
    return get_remote_address(request)


limiter = Limiter(key_func=get_user_id)
