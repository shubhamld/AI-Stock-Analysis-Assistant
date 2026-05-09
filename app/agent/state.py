from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages


class State(TypedDict):
    messages: Annotated[list, add_messages]
    summary: str
    last_summary_model_call_count: int   # model_call_count value when summary was last generated
    model_call_count: int    # incremented every call_model invocation
