import pytest
from unittest.mock import MagicMock, patch
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage


def make_state(messages=None, summary="", model_call_count=0, last_summary_model_call_count=0):
    return {
        "messages": messages or [HumanMessage("What is AAPL price?")],
        "summary": summary,
        "model_call_count": model_call_count,
        "last_summary_model_call_count": last_summary_model_call_count,
    }


def make_config(use_summary=True, thread_id="test-thread"):
    return {
        "configurable": {"thread_id": thread_id, "use_summary": use_summary},
        "metadata": {"step": 1},
    }


@patch("app.agent.agent.model")
def test_call_model_trimmed_path(mock_model):
    mock_model.invoke.return_value = AIMessage("AAPL is at $210")
    from app.agent.nodes import call_model

    state = make_state(messages=[HumanMessage(f"msg {i}") for i in range(10)])
    config = make_config(use_summary=False)
    result = call_model(state, config)

    called_messages = mock_model.invoke.call_args[0][0]
    # Should have system prompt + at most messages_to_keep messages
    assert any(isinstance(m, SystemMessage) for m in called_messages)
    assert result["model_call_count"] == 1


@patch("app.agent.agent.model")
def test_call_model_summary_path(mock_model):
    mock_model.invoke.return_value = AIMessage("MSFT was higher")
    from app.agent.nodes import call_model

    state = make_state(
        messages=[HumanMessage("Which was higher?"), AIMessage("AAPL was $210"), HumanMessage("And MSFT?")],
        summary="User discussed AAPL at $210 and MSFT at $415.",
    )
    config = make_config(use_summary=True)
    result = call_model(state, config)

    called_messages = mock_model.invoke.call_args[0][0]
    # Summary should be in system messages
    summary_msgs = [m for m in called_messages if isinstance(m, SystemMessage) and "summary" in m.content.lower()]
    assert len(summary_msgs) == 1
    # Only last human message, not full history
    human_msgs = [m for m in called_messages if isinstance(m, HumanMessage)]
    assert len(human_msgs) == 1
    assert human_msgs[0].content == "And MSFT?"


@patch("app.agent.agent.model")
def test_call_model_increments_count(mock_model):
    mock_model.invoke.return_value = AIMessage("response")
    from app.agent.nodes import call_model

    state = make_state(model_call_count=5)
    result = call_model(state, make_config())
    assert result["model_call_count"] == 6


@patch("app.agent.agent.model")
def test_call_model_handles_none_count(mock_model):
    mock_model.invoke.return_value = AIMessage("response")
    from app.agent.nodes import call_model

    state = make_state()
    state["model_call_count"] = None
    result = call_model(state, make_config())
    assert result["model_call_count"] == 1


@patch("app.agent.agent.model")
def test_maybe_summarize_skips_below_threshold(mock_model):
    from app.agent.nodes import maybe_summarize

    state = make_state(model_call_count=5, last_summary_model_call_count=0)
    result = maybe_summarize(state)
    assert result == {}
    mock_model.invoke.assert_not_called()


@patch("app.agent.agent.model")
def test_maybe_summarize_triggers_at_threshold(mock_model):
    mock_model.invoke.return_value = MagicMock(content="Summary of conversation.")
    from app.agent.nodes import maybe_summarize

    state = make_state(model_call_count=10, last_summary_model_call_count=0)
    result = maybe_summarize(state)

    assert result["summary"] == "Summary of conversation."
    assert result["last_summary_model_call_count"] == 10


@patch("app.agent.agent.model")
def test_maybe_summarize_uses_update_prompt_when_summary_exists(mock_model):
    mock_model.invoke.return_value = MagicMock(content="Updated summary.")
    from app.agent.nodes import maybe_summarize
    from app.agent.prompts import UPDATE_SUMMARY_PROMPT

    state = make_state(
        model_call_count=20,
        last_summary_model_call_count=10,
        summary="Previous summary content.",
    )
    result = maybe_summarize(state)

    called_messages = mock_model.invoke.call_args[0][0]
    assert any(UPDATE_SUMMARY_PROMPT in m.content for m in called_messages if isinstance(m, SystemMessage))
    assert result["summary"] == "Updated summary."


def test_route_after_model_to_tools():
    from app.agent.nodes import route_after_model

    ai_msg = AIMessage("calling tool", tool_calls=[{"name": "get_stock_price", "args": {"ticker": "AAPL"}, "id": "1"}])
    state = make_state(messages=[HumanMessage("price?"), ai_msg])
    assert route_after_model(state) == "tools"


def test_route_after_model_to_summarize():
    from app.agent.nodes import route_after_model

    state = make_state(messages=[HumanMessage("price?"), AIMessage("AAPL is $210")])
    assert route_after_model(state) == "summarize"
