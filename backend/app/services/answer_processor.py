"""Validates, normalizes, and stores user discovery answers."""

from dataclasses import dataclass
from typing import Any, Optional

from app.core.exceptions import AppException
from app.schemas.discovery import DiscoveryQuestion, QuestionType
from app.services.discovery_plans import MAX_FOLLOW_UPS_PER_TOPIC

VAGUE_TEXT_ANSWERS = {
    "idk",
    "i don't know",
    "i dont know",
    "not sure",
    "anything",
    "everything",
    "same",
    "na",
    "n/a",
    "none",
    "yes",
    "no",
    "ok",
    "okay",
}


@dataclass
class ProcessedAnswerResult:
    """Updated state produced after accepting a business owner's answer."""

    normalized_answer: str
    collected_information: dict[str, Any]
    covered_topics: list[str]
    follow_up_counts: dict[str, int]
    needs_follow_up_on: Optional[str] = None


class AnswerProcessor:
    """Validates and maps user responses into structured discovery state."""

    @staticmethod
    def _is_vague_answer(answer: str, question: DiscoveryQuestion) -> bool:
        if question.question_type != QuestionType.TEXT:
            return False
        if question.is_follow_up:
            return False
        lowered = answer.strip().lower()
        return len(lowered) < 4 or lowered in VAGUE_TEXT_ANSWERS

    @classmethod
    def process_answer(
        cls,
        *,
        answer: str,
        current_question: DiscoveryQuestion,
        collected_information: dict[str, Any],
        covered_topics: list[str],
        follow_up_counts: dict[str, int],
    ) -> ProcessedAnswerResult:
        """Validate the user answer and update collected discovery information."""
        cleaned_answer = answer.strip()
        if not cleaned_answer:
            raise AppException(
                message="Please enter an answer before continuing.",
                status_code=422,
                code="EMPTY_ANSWER",
            )

        field = current_question.field
        updated_collected = dict(collected_information)
        updated_covered = list(covered_topics)
        updated_follow_ups = dict(follow_up_counts)

        # Merge answer cleanly if a follow-up adds detail to an initial response
        if field in updated_collected and current_question.is_follow_up:
            previous = str(updated_collected[field]).strip()
            if previous and previous.lower() not in VAGUE_TEXT_ANSWERS:
                updated_collected[field] = f"{previous} — {cleaned_answer}"
            else:
                updated_collected[field] = cleaned_answer
        else:
            updated_collected[field] = cleaned_answer

        follow_ups_used = updated_follow_ups.get(field, 0)
        needs_follow_up_on: Optional[str] = None

        if (
            current_question.is_required
            and follow_ups_used < MAX_FOLLOW_UPS_PER_TOPIC
            and cls._is_vague_answer(cleaned_answer, current_question)
        ):
            updated_follow_ups[field] = follow_ups_used + 1
            needs_follow_up_on = field
        else:
            if field not in updated_covered:
                updated_covered.append(field)

        return ProcessedAnswerResult(
            normalized_answer=cleaned_answer,
            collected_information=updated_collected,
            covered_topics=updated_covered,
            follow_up_counts=updated_follow_ups,
            needs_follow_up_on=needs_follow_up_on,
        )
