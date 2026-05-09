import uuid
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from langchain_core.globals import set_debug, set_verbose
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.deps import verify_session
from app.schemas.chat import ErrorResponse
from app.api.limiter import limiter
from app.api.routes import chat, health, internal, session, thread
from app.config import settings
from app.database import checkpointer, pool
from app.logger import logger

if settings.debug:
    set_debug(True)
    set_verbose(True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing Database...")
    try:
        checkpointer.setup()
        print("Database tables verified/created.")
    except Exception as e:
        print(f"Database setup failed: {e}")

    yield

    print("Closing Database Pool...")
    pool.close()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.include_router(health.router)
app.include_router(session.router)
app.include_router(chat.router, dependencies=[Depends(verify_session)])
app.include_router(thread.router, dependencies=[Depends(verify_session)])
app.include_router(internal.router, dependencies=[Depends(verify_session)])


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error("Unhandled exception", extra={"request_id": request_id, "error": str(exc)})
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(error="Internal server error", request_id=request_id).model_dump(),
    )
