"""MongoDB document mapping and index setup for the conversations collection."""

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo.asynchronous.collection import AsyncCollection

from app.schemas.discovery import (
    ConversationMessage,
    ConversationStatus,
    DiscoveryProgress,
    DiscoveryQuestion,
    DiscoverySessionResponse,
)

CONVERSATIONS_COLLECTION = "conversations"


def generate_conversation_id() -> str:
    """Generate a URL-safe unique conversation identifier."""
    return f"conv_{uuid4().hex[:12]}"


def build_conversation_document(
    *,
    business_id: str,
    business_name: str,
    business_category: str,
    initial_question: DiscoveryQuestion,
    initial_progress: DiscoveryProgress,
) -> dict[str, Any]:
    """Create a new MongoDB document for an in-progress discovery conversation."""
    now = datetime.now(timezone.utc)
    conv_id = generate_conversation_id()
    first_message = ConversationMessage(
        role="assistant",
        content=initial_question.assistant_message,
        question_id=initial_question.question_id,
        field=initial_question.field,
        timestamp=now,
    )

    return {
        "_id": conv_id,
        "conversation_id": conv_id,
        "business_id": business_id,
        "business_name": business_name,
        "business_category": business_category,
        "status": ConversationStatus.IN_PROGRESS.value,
        "current_question": initial_question.model_dump(mode="json"),
        "collected_information": {},
        "covered_topics": [],
        "follow_up_counts": {},
        "messages": [first_message.model_dump(mode="json")],
        "progress": initial_progress.model_dump(mode="json"),
        "completion_message": None,
        "created_at": now,
        "updated_at": now,
        "completed_at": None,
    }


def serialize_conversation_to_response(document: dict[str, Any]) -> DiscoverySessionResponse:
    """Map a MongoDB conversation document into a DiscoverySessionResponse."""
    current_q: Optional[DiscoveryQuestion] = None
    if document.get("current_question"):
        current_q = DiscoveryQuestion(**document["current_question"])

    return DiscoverySessionResponse(
        conversation_id=document.get("conversation_id") or document["_id"],
        business_id=document["business_id"],
        business_name=document.get("business_name", ""),
        business_category=document.get("business_category", "other"),
        status=ConversationStatus(document["status"]),
        current_question=current_q,
        collected_information=document.get("collected_information", {}),
        covered_topics=document.get("covered_topics", []),
        messages=[ConversationMessage(**msg) for msg in document.get("messages", [])],
        progress=DiscoveryProgress(**document["progress"]),
        completion_message=document.get("completion_message"),
        created_at=document["created_at"],
        updated_at=document["updated_at"],
        completed_at=document.get("completed_at"),
    )


async def ensure_conversation_indexes(collection: AsyncCollection) -> None:
    """Ensure unique business_id constraint (one active discovery session per business)."""
    await collection.create_index("business_id", unique=True)
    await collection.create_index("conversation_id", unique=True)
