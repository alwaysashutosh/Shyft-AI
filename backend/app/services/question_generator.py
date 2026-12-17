"""Generates contextual, non-repetitive discovery questions via Gemini with deterministic fallback."""

import logging
from pathlib import Path
from typing import Optional

from app.schemas.discovery import (
    DiscoveryQuestion,
    GeminiDiscoveryDecision,
    QuestionType,
)
from app.services.discovery_context import DiscoveryContext, DiscoveryContextManager
from app.services.discovery_plans import DiscoveryTopicSpec
from app.services.gemini_service import GeminiService, GeminiUnavailableError

logger = logging.getLogger("shyft_studio.question_generator")

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


class QuestionGenerator:
    """Produces the next discovery question using Gemini or deterministic fallback."""

    def __init__(self, gemini_service: Optional[GeminiService] = None) -> None:
        self._gemini = gemini_service or GeminiService()
        self._system_prompt = (PROMPTS_DIR / "discovery_system.txt").read_text(
            encoding="utf-8"
        )
        self._question_template = (PROMPTS_DIR / "discovery_question.txt").read_text(
            encoding="utf-8"
        )

    def _build_question_id(
        self,
        *,
        field: str,
        questions_asked: int,
        is_follow_up: bool,
        follow_up_count: int,
    ) -> str:
        if is_follow_up:
            return f"q_{field}_followup_{max(1, follow_up_count)}"
        return f"q_{field}_{questions_asked + 1}"

    def _build_fallback_question(self, context: DiscoveryContext) -> DiscoveryQuestion:
        """Deterministic fallback question when Gemini is unavailable or invalid."""
        if context.needs_follow_up_on:
            field = context.needs_follow_up_on
            topic = context.plan.get_topic(field)
            label = topic.label if topic else "More Details"
            stage = topic.stage if topic else context.current_stage
            follow_count = context.follow_up_counts.get(field, 1)

            return DiscoveryQuestion(
                question_id=self._build_question_id(
                    field=field,
                    questions_asked=context.questions_asked,
                    is_follow_up=True,
                    follow_up_count=follow_count,
                ),
                field=field,
                label=label,
                stage=stage,
                assistant_message=(
                    f"Could you share a little more detail about {label.lower()} "
                    f"for {context.business.business_name}? Even a short example helps."
                ),
                question_type=QuestionType.TEXT,
                suggested_answers=[],
                is_required=topic.required if topic else True,
                is_follow_up=True,
            )

        candidates = context.missing_mandatory_topics or context.remaining_optional_topics
        if not candidates:
            # Defensive safeguard; engine checks completion before calling generator
            topic = context.ordered_topics[0]
        else:
            topic = candidates[0]

        formatted_message = topic.default_question.format(
            business_name=context.business.business_name,
            city=context.business.location.city,
        )

        return DiscoveryQuestion(
            question_id=self._build_question_id(
                field=topic.field,
                questions_asked=context.questions_asked,
                is_follow_up=False,
                follow_up_count=0,
            ),
            field=topic.field,
            label=topic.label,
            stage=topic.stage,
            assistant_message=formatted_message,
            question_type=topic.question_type,
            suggested_answers=(
                list(topic.default_suggested_answers)
                if topic.question_type != QuestionType.TEXT
                else []
            ),
            is_required=topic.required,
            is_follow_up=False,
        )

    def _validate_and_normalize_decision(
        self,
        decision: GeminiDiscoveryDecision,
        context: DiscoveryContext,
    ) -> Optional[DiscoveryQuestion]:
        """Validate Gemini's structured output against allowed discovery topics."""
        allowed = context.allowed_next_fields
        if decision.field not in allowed:
            logger.warning(
                "Gemini selected disallowed/covered field '%s'; falling back.",
                decision.field,
            )
            return None

        topic: Optional[DiscoveryTopicSpec] = context.plan.get_topic(decision.field)
        if topic is None:
            return None

        is_follow_up = context.needs_follow_up_on == decision.field
        follow_count = context.follow_up_counts.get(decision.field, 0)

        question_type = decision.question_type
        if question_type == QuestionType.TEXT:
            suggested_answers: list[str] = []
        else:
            suggested_answers = list(decision.suggested_answers) or list(
                topic.default_suggested_answers
            )
            if not suggested_answers:
                question_type = QuestionType.TEXT

        assistant_message = decision.assistant_message.strip()
        if not assistant_message:
            return None

        return DiscoveryQuestion(
            question_id=self._build_question_id(
                field=topic.field,
                questions_asked=context.questions_asked,
                is_follow_up=is_follow_up,
                follow_up_count=follow_count,
            ),
            field=topic.field,
            label=topic.label,
            stage=topic.stage,
            assistant_message=assistant_message,
            question_type=question_type,
            suggested_answers=suggested_answers,
            is_required=topic.required,
            is_follow_up=is_follow_up,
        )

    async def generate_next_question(
        self,
        context: DiscoveryContext,
    ) -> DiscoveryQuestion:
        """Generate the next contextual question via Gemini, with safe fallback."""
        if not context.allowed_next_fields:
            return self._build_fallback_question(context)

        if not self._gemini.is_configured:
            logger.info("Gemini API key not configured; using deterministic discovery question.")
            return self._build_fallback_question(context)

        prompt_vars = DiscoveryContextManager.format_prompt_variables(context)
        user_prompt = self._question_template.format(**prompt_vars)

        try:
            decision = await self._gemini.generate_structured_json(
                system_prompt=self._system_prompt,
                user_prompt=user_prompt,
                response_schema=GeminiDiscoveryDecision,
            )
            validated = self._validate_and_normalize_decision(decision, context)
            if validated is not None:
                return validated
        except GeminiUnavailableError as exc:
            logger.warning("Using fallback question because Gemini failed: %s", exc)
        except Exception as exc:
            logger.warning(
                "Unexpected error generating Gemini question (%s); using fallback.",
                exc.__class__.__name__,
            )

        return self._build_fallback_question(context)
