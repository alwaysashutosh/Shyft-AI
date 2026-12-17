"""Builds structured discovery context from onboarding data and conversation history."""

from dataclasses import dataclass
import json
from typing import Any, Optional

from app.schemas.business import BusinessResponse
from app.services.discovery_plans import (
    CategoryDiscoveryPlan,
    DiscoveryTopicSpec,
    get_discovery_plan,
    order_topics_for_goal,
)


@dataclass
class DiscoveryContext:
    """In-memory snapshot used by QuestionGenerator and DiscoveryProgressManager."""

    business: BusinessResponse
    plan: CategoryDiscoveryPlan
    ordered_topics: list[DiscoveryTopicSpec]
    collected_information: dict[str, Any]
    covered_topics: list[str]
    follow_up_counts: dict[str, int]
    messages: list[dict[str, Any]]
    missing_mandatory_topics: list[DiscoveryTopicSpec]
    remaining_optional_topics: list[DiscoveryTopicSpec]
    current_stage: str
    questions_asked: int
    needs_follow_up_on: Optional[str] = None

    @property
    def allowed_next_fields(self) -> set[str]:
        """Return fields that may legitimately be asked next."""
        if self.needs_follow_up_on:
            return {self.needs_follow_up_on}
        uncovered = {
            t.field
            for t in (self.missing_mandatory_topics + self.remaining_optional_topics)
        }
        return uncovered


class DiscoveryContextManager:
    """Constructs DiscoveryContext from a business record and conversation state."""

    @staticmethod
    def build_context(
        *,
        business: BusinessResponse,
        collected_information: dict[str, Any],
        covered_topics: list[str],
        follow_up_counts: dict[str, int],
        messages: list[dict[str, Any]],
        needs_follow_up_on: Optional[str] = None,
    ) -> DiscoveryContext:
        plan = get_discovery_plan(business.category)
        ordered_topics = order_topics_for_goal(plan, business.primary_goal)
        covered_set = set(covered_topics)

        missing_mandatory = [
            t for t in ordered_topics if t.required and t.field not in covered_set
        ]
        remaining_optional = [
            t for t in ordered_topics if not t.required and t.field not in covered_set
        ]

        if needs_follow_up_on:
            follow_topic = plan.get_topic(needs_follow_up_on)
            current_stage = follow_topic.stage if follow_topic else "Clarification"
        elif missing_mandatory:
            current_stage = missing_mandatory[0].stage
        elif remaining_optional:
            current_stage = remaining_optional[0].stage
        else:
            current_stage = "Completed"

        questions_asked = sum(1 for msg in messages if msg.get("role") == "assistant")

        return DiscoveryContext(
            business=business,
            plan=plan,
            ordered_topics=ordered_topics,
            collected_information=dict(collected_information),
            covered_topics=list(covered_topics),
            follow_up_counts=dict(follow_up_counts),
            messages=list(messages),
            missing_mandatory_topics=missing_mandatory,
            remaining_optional_topics=remaining_optional,
            current_stage=current_stage,
            questions_asked=questions_asked,
            needs_follow_up_on=needs_follow_up_on,
        )

    @staticmethod
    def format_prompt_variables(context: DiscoveryContext) -> dict[str, str]:
        """Serialize DiscoveryContext into concise, prompt-safe template values."""
        biz = context.business
        location_parts = [biz.location.city, biz.location.country]
        if biz.location.address:
            location_parts.insert(0, biz.location.address)

        recent_messages = context.messages[-10:]
        if recent_messages:
            qa_lines = [
                f"{'Assistant' if m['role'] == 'assistant' else 'Owner'} ({m.get('field') or m.get('question_id')}): {m['content']}"
                for m in recent_messages
            ]
            qa_history = "\n".join(qa_lines)
        else:
            qa_history = "None yet (this is the opening question)."

        missing_mandatory_text = (
            "\n".join(
                f"- {t.field} ({t.label}) [preferred_type={t.question_type.value}]"
                for t in context.missing_mandatory_topics
            )
            if context.missing_mandatory_topics
            else "None"
        )

        optional_text = (
            "\n".join(
                f"- {t.field} ({t.label}) [preferred_type={t.question_type.value}]"
                for t in context.remaining_optional_topics
            )
            if context.remaining_optional_topics
            else "None"
        )

        allowed_fields = sorted(context.allowed_next_fields)

        return {
            "business_name": biz.business_name,
            "business_category": biz.category.value,
            "business_description": biz.description,
            "business_location": ", ".join(location_parts),
            "primary_goal": biz.primary_goal.value,
            "current_stage": context.current_stage,
            "questions_asked": str(context.questions_asked),
            "max_questions": str(context.plan.max_questions),
            "follow_up_field": context.needs_follow_up_on or "None",
            "qa_history": qa_history,
            "collected_information": (
                json.dumps(context.collected_information, ensure_ascii=False)
                if context.collected_information
                else "{}"
            ),
            "missing_mandatory_topics": missing_mandatory_text,
            "optional_topics": optional_text,
            "allowed_fields": json.dumps(allowed_fields),
        }
