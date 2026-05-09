from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from app.agent.agent import agent
from app.schemas.chat import ErrorResponse

router = APIRouter(prefix="/internal")


@router.get("/graph", response_class=PlainTextResponse, responses={
    401: {"model": ErrorResponse, "description": "Unauthorized"},
})
async def get_graph_diagram():
    return agent.get_graph().draw_mermaid()
