from fastapi import APIRouter
from fastapi.responses import JSONResponse
from app.config import settings
from app.database import pool
from app.schemas.chat import ErrorResponse

router = APIRouter(prefix="/health")


@router.get("/live")
async def liveness():
    return {"status": "ok"}


@router.get("/ready", responses={503: {"model": ErrorResponse, "description": "Service not ready"}})
async def readiness():
    db_ok = False
    try:
        with pool.connection() as conn:
            conn.execute("SELECT 1")
        db_ok = True
    except Exception:
        pass

    ready = db_ok
    return JSONResponse(
        content={"status": "ready" if ready else "not ready", "db": db_ok, "model": settings.gemini_model},
        status_code=200 if ready else 503,
    )
