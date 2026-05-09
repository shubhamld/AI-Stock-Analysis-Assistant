from fastapi import APIRouter, Depends, Query
from app.agent.agent import agent
from app.api.deps import verify_session
from app.schemas.chat import ErrorResponse

router = APIRouter()


@router.get("/api/thread/{threadId}/message-count", responses={
    401: {"model": ErrorResponse, "description": "Unauthorized"},
    500: {"model": ErrorResponse, "description": "Internal server error"},
})
async def message_count(threadId: str, user_id: str = Depends(verify_session)):
    config = {"configurable": {"thread_id": threadId}}
    state = agent.get_state(config)
    return {"thread_id": threadId, "count": len(state.values.get("messages", []))}


@router.get("/api/thread/{threadId}", responses={
    401: {"model": ErrorResponse, "description": "Unauthorized"},
    500: {"model": ErrorResponse, "description": "Internal server error"},
})
async def chat_history(
    threadId: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(verify_session),
):
    config = {
        "configurable": {"thread_id": threadId},
        "metadata": {
            "user_id": user_id,
            "role": "user",
            "application": "stock-analysis-assistant",
        },
    }
    history = []
    for state_snapshot in agent.get_state_history(config):
        history.append({
            "checkpoint_id": state_snapshot.config["configurable"]["checkpoint_id"],
            "messages": state_snapshot.values.get("messages", []),
        })

    return history[offset: offset + limit]
