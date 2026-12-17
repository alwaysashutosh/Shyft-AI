"""Orchestrates adaptive AI discovery sessions, persistence, and completion."""

from datetime import datetime, timezone
import logging
from typing import Any, Optional

from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.exceptions import AppException
from app.database.mongodb import mongodb_manager
from app.models.conversation import (
    CONVERSATIONS_COLLECTION,
    build_conversation_document,
    serialize_conversation_to_response,
)
from app.schemas.discovery import (
    ConversationMessage,
    ConversationStatus,
    DiscoveryProgressResponse,
    DiscoverySessionResponse,
)
from app.services.answer_processor import AnswerProcessor
from app.services.business_service import BusinessService
from app.services.discovery_context import DiscoveryContextManager
from app.services.discovery_progress import DiscoveryProgressManager
from app.services.question_generator import QuestionGenerator

logger = logging.getLogger("shyft_studio.discovery")


class DiscoveryEngine:
    """Coordinates business lookup, conversation state, Gemini questions, and MongoDB."""

    def __init__(self, question_generator: Optional[QuestionGenerator] = None) -> None:
        self._question_generator = question_generator or QuestionGenerator()

    @staticmethod
    def _get_collection() -> AsyncCollection:
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable. Please try again shortly.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )
        return mongodb_manager.get_collection(CONVERSATIONS_COLLECTION)

    @classmethod
    async def _find_by_conversation_id(cls, conversation_id: str) -> dict[str, Any]:
        cleaned_id = conversation_id.strip()
        if not cleaned_id:
            raise AppException(
                message="A valid conversation ID is required.",
                status_code=400,
                code="INVALID_CONVERSATION_ID",
            )

        collection = cls._get_collection()
        try:
            doc = await collection.find_one({"_id": cleaned_id})
        except PyMongoError as exc:
            logger.error(
                "Database error loading conversation '%s': %s",
                cleaned_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to load discovery conversation right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None:
            raise AppException(
                message="Discovery conversation was not found.",
                status_code=404,
                code="CONVERSATION_NOT_FOUND",
            )
        return doc

    async def start_or_resume(self, business_id: str) -> DiscoverySessionResponse:
        """Create a new discovery session or resume the existing one for a business."""
        business = await BusinessService.get_business_by_id(business_id)
        collection = self._get_collection()

        try:
            existing = await collection.find_one({"business_id": business.business_id})
        except PyMongoError as exc:
            logger.error(
                "Failed checking existing conversation for '%s': %s",
                business.business_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to start discovery right now. Please try again.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if existing is not None:
            # Self-heal if a prior turn saved the answer before persisting the next question
            if (
                existing.get("status") == ConversationStatus.IN_PROGRESS.value
                and existing.get("current_question") is None
            ):
                ctx = DiscoveryContextManager.build_context(
                    business=business,
                    collected_information=existing.get("collected_information", {}),
                    covered_topics=existing.get("covered_topics", []),
                    follow_up_counts=existing.get("follow_up_counts", {}),
                    messages=existing.get("messages", []),
                )
                recovered_q = await self._question_generator.generate_next_question(ctx)
                now = datetime.now(timezone.utc)
                assistant_msg = ConversationMessage(
                    role="assistant",
                    content=recovered_q.assistant_message,
                    question_id=recovered_q.question_id,
                    field=recovered_q.field,
                    timestamp=now,
                ).model_dump(mode="json")
                messages = [*existing.get("messages", []), assistant_msg]
                await collection.update_one(
                    {"_id": existing["_id"]},
                    {
                        "$set": {
                            "current_question": recovered_q.model_dump(mode="json"),
                            "messages": messages,
                            "updated_at": now,
                        }
                    },
                )
                existing = await self._find_by_conversation_id(existing["_id"])
            return serialize_conversation_to_response(existing)

        initial_context = DiscoveryContextManager.build_context(
            business=business,
            collected_information={},
            covered_topics=[],
            follow_up_counts={},
            messages=[],
        )
        first_question = await self._question_generator.generate_next_question(
            initial_context
        )
        # Recompute progress with questions_asked=1 reflecting the first prompt
        context_with_first_q = DiscoveryContextManager.build_context(
            business=business,
            collected_information={},
            covered_topics=[],
            follow_up_counts={},
            messages=[
                {
                    "role": "assistant",
                    "content": first_question.assistant_message,
                    "question_id": first_question.question_id,
                    "field": first_question.field,
                }
            ],
        )
        initial_progress = DiscoveryProgressManager.calculate_progress(
            context_with_first_q,
            is_completed=False,
        )

        document = build_conversation_document(
            business_id=business.business_id,
            business_name=business.business_name,
            business_category=business.category.value,
            initial_question=first_question,
            initial_progress=initial_progress,
        )

        try:
            await collection.insert_one(document)
        except DuplicateKeyError:
            # Handle race condition if two /discovery/start requests arrived together
            existing = await collection.find_one({"business_id": business.business_id})
            if existing is not None:
                return serialize_conversation_to_response(existing)
            raise AppException(
                message="Could not initialize discovery session. Please retry.",
                status_code=409,
                code="DISCOVERY_START_CONFLICT",
            )
        except PyMongoError as exc:
            logger.error(
                "Failed persisting new conversation for '%s': %s",
                business.business_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to save discovery session right now. Please try again.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info(
            "Started discovery session '%s' for business '%s'.",
            document["conversation_id"],
            business.business_id,
        )
        return serialize_conversation_to_response(document)

    async def submit_answer(
        self,
        *,
        conversation_id: str,
        question_id: str,
        answer: str,
    ) -> DiscoverySessionResponse:
        """Persist a validated answer first, then decide completion or next question."""
        doc = await self._find_by_conversation_id(conversation_id)

        if doc.get("status") == ConversationStatus.COMPLETED.value:
            raise AppException(
                message="This discovery session is already completed.",
                status_code=409,
                code="CONVERSATION_ALREADY_COMPLETED",
            )

        current_q_raw = doc.get("current_question")
        if not current_q_raw or current_q_raw.get("question_id") != question_id:
            raise AppException(
                message="This question has already been answered or is out of date.",
                status_code=409,
                code="STALE_OR_DUPLICATE_QUESTION",
            )

        business = await BusinessService.get_business_by_id(doc["business_id"])
        session_snapshot = serialize_conversation_to_response(doc)
        current_question = session_snapshot.current_question
        assert current_question is not None

        processed = AnswerProcessor.process_answer(
            answer=answer,
            current_question=current_question,
            collected_information=doc.get("collected_information", {}),
            covered_topics=doc.get("covered_topics", []),
            follow_up_counts=doc.get("follow_up_counts", {}),
        )

        now = datetime.now(timezone.utc)
        user_message = ConversationMessage(
            role="user",
            content=processed.normalized_answer,
            question_id=current_question.question_id,
            field=current_question.field,
            timestamp=now,
        ).model_dump(mode="json")

        updated_messages = [*doc.get("messages", []), user_message]

        post_answer_context = DiscoveryContextManager.build_context(
            business=business,
            collected_information=processed.collected_information,
            covered_topics=processed.covered_topics,
            follow_up_counts=processed.follow_up_counts,
            messages=updated_messages,
            needs_follow_up_on=processed.needs_follow_up_on,
        )
        interim_progress = DiscoveryProgressManager.calculate_progress(
            post_answer_context,
            is_completed=False,
        )

        collection = self._get_collection()

        # Step 1: Persist the accepted answer atomically BEFORE calling Gemini
        try:
            answer_update = await collection.update_one(
                {
                    "_id": doc["_id"],
                    "status": ConversationStatus.IN_PROGRESS.value,
                    "current_question.question_id": question_id,
                },
                {
                    "$set": {
                        "collected_information": processed.collected_information,
                        "covered_topics": processed.covered_topics,
                        "follow_up_counts": processed.follow_up_counts,
                        "messages": updated_messages,
                        "progress": interim_progress.model_dump(mode="json"),
                        "current_question": None,
                        "updated_at": now,
                    }
                },
            )
        except PyMongoError as exc:
            logger.error(
                "Failed persisting answer for '%s': %s",
                conversation_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to save your answer right now. Please try again.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        if answer_update.matched_count == 0:
            raise AppException(
                message="This question has already been answered.",
                status_code=409,
                code="STALE_OR_DUPLICATE_QUESTION",
            )

        # Step 2: Decide completion or generate the next question
        should_finish, completion_reason = DiscoveryProgressManager.should_complete(
            post_answer_context
        )
        next_now = datetime.now(timezone.utc)

        if should_finish:
            final_progress = DiscoveryProgressManager.calculate_progress(
                post_answer_context,
                is_completed=True,
            )
            if completion_reason == "max_questions_reached" and final_progress.missing_fields:
                closing_text = (
                    f"Thank you for sharing all of this about {business.business_name}. "
                    "We have plenty of context to get started on your website plan now."
                )
            else:
                closing_text = (
                    f"Thanks so much — I now have everything I need to understand "
                    f"{business.business_name} and plan a website tailored to your customers."
                )

            closing_msg = ConversationMessage(
                role="assistant",
                content=closing_text,
                question_id="discovery_complete",
                field=None,
                timestamp=next_now,
            ).model_dump(mode="json")

            final_messages = [*updated_messages, closing_msg]

            try:
                await collection.update_one(
                    {"_id": doc["_id"]},
                    {
                        "$set": {
                            "status": ConversationStatus.COMPLETED.value,
                            "current_question": None,
                            "messages": final_messages,
                            "progress": final_progress.model_dump(mode="json"),
                            "completion_message": closing_text,
                            "updated_at": next_now,
                            "completed_at": next_now,
                        }
                    },
                )
            except PyMongoError as exc:
                logger.error(
                    "Failed finalizing completed conversation '%s': %s",
                    conversation_id,
                    exc.__class__.__name__,
                )
                raise AppException(
                    message="Your answer was saved, but we couldn't finalize the session. Please refresh.",
                    status_code=503,
                    code="DATABASE_WRITE_FAILED",
                ) from exc

            logger.info(
                "Completed discovery session '%s' (%s).",
                conversation_id,
                completion_reason,
            )
            updated_doc = await self._find_by_conversation_id(conversation_id)
            return serialize_conversation_to_response(updated_doc)

        # Step 3: Generate next question and persist
        next_question = await self._question_generator.generate_next_question(
            post_answer_context
        )
        assistant_msg = ConversationMessage(
            role="assistant",
            content=next_question.assistant_message,
            question_id=next_question.question_id,
            field=next_question.field,
            timestamp=next_now,
        ).model_dump(mode="json")

        final_messages = [*updated_messages, assistant_msg]
        context_with_next_q = DiscoveryContextManager.build_context(
            business=business,
            collected_information=processed.collected_information,
            covered_topics=processed.covered_topics,
            follow_up_counts=processed.follow_up_counts,
            messages=final_messages,
            needs_follow_up_on=processed.needs_follow_up_on,
        )
        updated_progress = DiscoveryProgressManager.calculate_progress(
            context_with_next_q,
            is_completed=False,
        )

        try:
            await collection.update_one(
                {"_id": doc["_id"]},
                {
                    "$set": {
                        "current_question": next_question.model_dump(mode="json"),
                        "messages": final_messages,
                        "progress": updated_progress.model_dump(mode="json"),
                        "updated_at": next_now,
                    }
                },
            )
        except PyMongoError as exc:
            logger.error(
                "Failed persisting next question for '%s': %s",
                conversation_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Your answer was saved, but loading the next question failed. Please refresh.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        updated_doc = await self._find_by_conversation_id(conversation_id)
        return serialize_conversation_to_response(updated_doc)

    async def get_conversation(self, conversation_id: str) -> DiscoverySessionResponse:
        """Retrieve full conversation state, history, and collected information."""
        doc = await self._find_by_conversation_id(conversation_id)
        return serialize_conversation_to_response(doc)

    async def get_progress(self, conversation_id: str) -> DiscoveryProgressResponse:
        """Retrieve lightweight progress metrics for a discovery session."""
        session = await self.get_conversation(conversation_id)
        return DiscoveryProgressResponse(
            conversation_id=session.conversation_id,
            business_id=session.business_id,
            status=session.status,
            progress=session.progress,
            updated_at=session.updated_at,
            completed_at=session.completed_at,
        )
