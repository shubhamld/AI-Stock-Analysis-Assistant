import time
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from app.agent.state import State
from app.agent.prompts import SYSTEM_PROMPT, SUMMARY_PROMPT, UPDATE_SUMMARY_PROMPT
from app.config import settings
from app.logger import logger


def call_model(state: State, config: RunnableConfig) -> dict:
    from app.agent.agent import model

    thread_id = config["configurable"].get("thread_id", "unknown")
    logger.info("Node entry: call_model", extra={"thread_id": thread_id, "message_count": len(state["messages"]), "model_call_count": state.get("model_call_count") or 0})
    start = time.time()

    messages = state["messages"]
    summary = state.get("summary", "")
    use_summary = config["configurable"].get("use_summary", True)

    system_messages = [SystemMessage(SYSTEM_PROMPT)]

    if use_summary and summary:
        last_human = next((m for m in reversed(messages) if isinstance(m, HumanMessage)), messages[-1])
        system_messages.append(SystemMessage(f"Previous conversation summary: {summary}"))
        invoke_messages = system_messages + [last_human]
        logger.debug("call_model: using summary path", extra={"thread_id": thread_id})
    else:
        trimmed = messages[-settings.messages_to_keep:] if len(messages) > settings.messages_to_keep else messages
        invoke_messages = system_messages + trimmed
        logger.debug("call_model: using trimmed path", extra={"thread_id": thread_id, "trimmed_count": len(trimmed)})

    response = model.invoke(invoke_messages)
    duration = round((time.time() - start) * 1000)
    logger.info("Node exit: call_model", extra={"thread_id": thread_id, "duration_ms": duration, "has_tool_calls": bool(getattr(response, "tool_calls", None))})

    return {"messages": [response], "model_call_count": (state.get("model_call_count") or 0) + 1}


def maybe_summarize(state: State) -> dict:
    from app.agent.agent import model

    model_call_count = state.get("model_call_count") or 0
    last_summary_model_call_count = state.get("last_summary_model_call_count") or 0

    logger.info("Node entry: maybe_summarize", extra={"model_call_count": model_call_count, "last_summary_model_call_count": last_summary_model_call_count})

    if model_call_count - last_summary_model_call_count < settings.summarize_every_n_calls:
        logger.debug("Node exit: maybe_summarize (skipped)", extra={"calls_until_next": settings.summarize_every_n_calls - (model_call_count - last_summary_model_call_count)})
        return {}

    logger.info("Node: maybe_summarize triggering summarization", extra={"model_call_count": model_call_count})
    start = time.time()

    messages = state["messages"]
    previous_summary = state.get("summary", "")
    new_messages = messages[-(settings.summarize_every_n_calls * 2):]

    new_text = "\n".join(
        f"{m.__class__.__name__}: {m.content}"
        for m in new_messages
        if hasattr(m, "content") and m.content
    )

    if previous_summary:
        prompt = UPDATE_SUMMARY_PROMPT
        content = f"Existing summary:\n{previous_summary}\n\nNew messages:\n{new_text}"
    else:
        prompt = SUMMARY_PROMPT
        content = f"Conversation to summarize:\n\n{new_text}"

    response = model.invoke([
        SystemMessage(prompt),
        HumanMessage(content),
    ])

    logger.info("Node exit: maybe_summarize (summarized)", extra={"duration_ms": round((time.time() - start) * 1000), "summary_length": len(response.content)})
    return {"summary": response.content, "last_summary_model_call_count": model_call_count}


def route_after_model(state: State):
    last = state["messages"][-1]
    has_tool_calls = bool(getattr(last, "tool_calls", None))
    route = "tools" if has_tool_calls else "summarize"
    logger.debug("Node: route_after_model", extra={"route": route})
    return route
