"""Pydantic schemas for the AI-powered adaptive discovery engine."""

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class QuestionType(str, Enum):
    """Supported conversational question input types."""

    TEXT = "text"
    SINGLE_CHOICE = "single_choice"
    MULTI_CHOICE = "multi_choice"


class ConversationStatus(str, Enum):
    """Discovery conversation lifecycle status."""

    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class DiscoveryQuestion(BaseModel):
    """A single discovery question presented to the business owner."""

    question_id: str
    field: str
    label: str
    stage: str
    assistant_message: str
    question_type: QuestionType = QuestionType.TEXT
    suggested_answers: list[str] = Field(default_factory=list)
    is_required: bool = True
    is_follow_up: bool = False


class GeminiDiscoveryDecision(BaseModel):
    """Structured output contract expected from Gemini for next-question generation."""

    model_config = ConfigDict(str_strip_whitespace=True)

    assistant_message: str = Field(..., min_length=1, max_length=600)
    question_id: str = Field(..., min_length=1, max_length=100)
    field: str = Field(..., min_length=1, max_length=100)
    question_type: QuestionType = QuestionType.TEXT
    suggested_answers: list[str] = Field(default_factory=list, max_length=6)
    is_required: bool = True
    discovery_complete: bool = False
    reason: str = Field(default="", max_length=300)

    @field_validator("suggested_answers", mode="before")
    @classmethod
    def clean_suggested_answers(cls, value: Any) -> list[str]:
        if not value:
            return []
        cleaned = []
        for item in value:
            if isinstance(item, str) and item.strip():
                cleaned.append(item.strip())
        return cleaned[:6]


class ConversationMessage(BaseModel):
    """Individual message stored in conversation history."""

    role: Literal["assistant", "user"]
    content: str
    question_id: str
    field: Optional[str] = None
    timestamp: datetime


class DiscoveryProgress(BaseModel):
    """Structured progress and completion tracking for a discovery session."""

    completed_fields: list[str] = Field(default_factory=list)
    completed_topics: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    missing_topics: list[str] = Field(default_factory=list)
    optional_remaining_fields: list[str] = Field(default_factory=list)
    current_stage: str = "Getting Started"
    questions_asked: int = 0
    max_questions: int = 8
    percentage: int = Field(default=0, ge=0, le=100)


class DiscoveryStartRequest(BaseModel):
    """Request body for POST /api/v1/discovery/start."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_id: str = Field(..., min_length=3, max_length=64)


class DiscoveryAnswerRequest(BaseModel):
    """Request body for POST /api/v1/discovery/answer."""

    model_config = ConfigDict(str_strip_whitespace=True)

    conversation_id: str = Field(..., min_length=3, max_length=64)
    question_id: str = Field(..., min_length=1, max_length=100)
    answer: str = Field(..., min_length=1, max_length=2000)

    @field_validator("answer")
    @classmethod
    def validate_non_empty_answer(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Please enter an answer before submitting.")
        return value.strip()


class DiscoverySessionResponse(BaseModel):
    """Full discovery session payload returned by start, answer, and get endpoints."""

    conversation_id: str
    business_id: str
    business_name: str
    business_category: str
    status: ConversationStatus
    current_question: Optional[DiscoveryQuestion] = None
    collected_information: dict[str, Any] = Field(default_factory=dict)
    covered_topics: list[str] = Field(default_factory=list)
    messages: list[ConversationMessage] = Field(default_factory=list)
    progress: DiscoveryProgress
    completion_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None


class DiscoveryProgressResponse(BaseModel):
    """Progress-only response for GET /api/v1/discovery/{conversation_id}/progress."""

    conversation_id: str
    business_id: str
    status: ConversationStatus
    progress: DiscoveryProgress
    updated_at: datetime
    completed_at: Optional[datetime] = None
