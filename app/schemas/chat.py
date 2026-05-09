from typing import Optional
from pydantic import BaseModel, Field, field_validator
import re


class ErrorResponse(BaseModel):
    error: str
    request_id: Optional[str] = None


class PromptObject(BaseModel):
    content: str = Field(min_length=1, max_length=10_000)
    id: Optional[str] = "1"
    role: Optional[str] = "user"


class RequestObject(BaseModel):
    prompt: PromptObject
    threadId: str = Field(min_length=1, max_length=100)
    responseId: Optional[str] = "none"
    use_summary: bool = True

    @field_validator("threadId")
    @classmethod
    def thread_id_safe(cls, v: str) -> str:
        if not re.match(r'^[\w\-]+$', v):
            raise ValueError("threadId must contain only alphanumeric characters, underscores, and hyphens")
        return v
