"""Calculates discovery progress and deterministic completion decisions."""

from app.schemas.discovery import DiscoveryProgress
from app.services.discovery_context import DiscoveryContext


class DiscoveryProgressManager:
    """Computes structured progress metrics and decides when discovery completes."""

    @staticmethod
    def calculate_progress(
        context: DiscoveryContext,
        *,
        is_completed: bool = False,
    ) -> DiscoveryProgress:
        """Build a DiscoveryProgress snapshot without exposing raw internals."""
        covered_set = set(context.covered_topics)
        mandatory_topics = [t for t in context.ordered_topics if t.required]
        optional_topics = [t for t in context.ordered_topics if not t.required]

        completed_topics = [
            t.label for t in context.ordered_topics if t.field in covered_set
        ]
        missing_fields = [t.field for t in context.missing_mandatory_topics]
        missing_topics = [t.label for t in context.missing_mandatory_topics]
        optional_remaining_fields = [t.field for t in context.remaining_optional_topics]

        if is_completed:
            percentage = 100
            current_stage = "Completed"
        elif not mandatory_topics:
            percentage = 0
            current_stage = context.current_stage
        else:
            covered_mandatory = sum(1 for t in mandatory_topics if t.field in covered_set)
            covered_optional = sum(1 for t in optional_topics if t.field in covered_set)

            mandatory_score = (covered_mandatory / len(mandatory_topics)) * 90.0
            optional_score = (
                (covered_optional / len(optional_topics)) * 10.0
                if optional_topics
                else 10.0
            )
            percentage = min(95, int(round(mandatory_score + optional_score)))
            current_stage = context.current_stage

        return DiscoveryProgress(
            completed_fields=list(context.covered_topics),
            completed_topics=completed_topics,
            missing_fields=missing_fields,
            missing_topics=missing_topics,
            optional_remaining_fields=optional_remaining_fields,
            current_stage=current_stage,
            questions_asked=context.questions_asked,
            max_questions=context.plan.max_questions,
            percentage=percentage,
        )

    @staticmethod
    def should_complete(context: DiscoveryContext) -> tuple[bool, str]:
        """Deterministically decide whether discovery has enough info or hit max limit."""
        if context.questions_asked >= context.plan.max_questions:
            return True, "max_questions_reached"

        if len(context.missing_mandatory_topics) > 0:
            return False, "missing_mandatory_fields"

        if context.needs_follow_up_on is not None:
            return False, "follow_up_pending"

        return True, "mandatory_fields_collected"
