import pytest
from pydantic import ValidationError
from app.schemas.chat import PromptObject, RequestObject


def test_valid_request():
    r = RequestObject(
        prompt=PromptObject(content="What is AAPL price?"),
        threadId="thread-123",
    )
    assert r.use_summary is True
    assert r.threadId == "thread-123"


def test_content_too_long():
    with pytest.raises(ValidationError):
        PromptObject(content="x" * 10_001)


def test_content_empty():
    with pytest.raises(ValidationError):
        PromptObject(content="")


def test_thread_id_invalid_chars():
    with pytest.raises(ValidationError):
        RequestObject(
            prompt=PromptObject(content="hello"),
            threadId="thread 123",  # space not allowed
        )


def test_thread_id_sql_injection():
    with pytest.raises(ValidationError):
        RequestObject(
            prompt=PromptObject(content="hello"),
            threadId="thread'; DROP TABLE checkpoints;--",
        )


def test_thread_id_valid_formats():
    for tid in ["abc", "thread-123", "thread_123", "ABC123"]:
        r = RequestObject(prompt=PromptObject(content="hi"), threadId=tid)
        assert r.threadId == tid


def test_use_summary_defaults_true():
    r = RequestObject(prompt=PromptObject(content="hi"), threadId="t1")
    assert r.use_summary is True


def test_use_summary_false():
    r = RequestObject(prompt=PromptObject(content="hi"), threadId="t1", use_summary=False)
    assert r.use_summary is False
