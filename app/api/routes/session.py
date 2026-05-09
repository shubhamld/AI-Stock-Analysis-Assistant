import uuid
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter
from jose import jwt
from app.config import settings

router = APIRouter()


@router.post("/api/session")
def create_session():
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(days=settings.jwt_expiry_days),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm="HS256")
    return {"token": token}
