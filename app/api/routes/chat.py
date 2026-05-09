import json
import time
from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from app.agent.agent import agent
from app.api.deps import verify_session
from app.api.limiter import limiter
from app.config import settings
from app.logger import logger
from app.schemas.chat import ErrorResponse, RequestObject

router = APIRouter()


@router.post("/api/chat", responses={
    401: {"model": ErrorResponse, "description": "Unauthorized"},
    422: {"model": ErrorResponse, "description": "Validation error"},
    429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    500: {"model": ErrorResponse, "description": "Internal server error"},
})
@limiter.limit(settings.rate_limit)
async def chat(request: Request, body: RequestObject, background_tasks: BackgroundTasks, user_id: str = Depends(verify_session)):
    config = define_config(body, user_id)
    return StreamingResponse(
        generate(body, config),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
        },
    )


def define_config(body: RequestObject, user_id: str) -> dict:
    return {
        "configurable": {
            "thread_id": body.threadId,
            "use_summary": body.use_summary,
        },
        "metadata": {
            "user_id": user_id,
            "role": body.prompt.role,
            "application": "stock-analysis-assistant",
        },
    }


def generate(body: RequestObject, config: dict):
    thread_id = body.threadId
    logger.info("Stream started", extra={"thread_id": thread_id})
    deadline = time.time() + settings.stream_timeout_seconds
    try:
        input_messages = [HumanMessage(body.prompt.content)]
        for token, metadata in agent.stream(
            {"messages": input_messages},
            stream_mode="messages",
            config=config,
        ):
            if time.time() > deadline:
                logger.warning("Stream timeout", extra={"thread_id": thread_id})
                yield json.dumps({"error": "Request timed out."})
                return
            content = token.content
            if isinstance(content, str):
                if content:
                    yield content
            elif isinstance(content, list):
                for block in content:
                    if isinstance(block, str) and block:
                        yield block
                    elif isinstance(block, dict) and block.get("text"):
                        yield block["text"]
        logger.info("Stream completed", extra={"thread_id": thread_id})
    except Exception as e:
        logger.error("Stream error", extra={"thread_id": thread_id, "error": str(e)})
        yield json.dumps({"error": "An error occurred while processing your request."})
