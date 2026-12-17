"""Safe, context-aware image prompt builder grounded in verified business facts."""

import json
import logging
from pathlib import Path
import re
from typing import Any, Optional

from app.schemas.business import BusinessCategory, BusinessResponse
from app.schemas.business_profile import BusinessProfileResponse
from app.schemas.image_generation import (
    AssetPromptResult,
    GeminiAssetPromptOutput,
    ImagePurpose,
    PromptSuggestionInput,
)
from app.schemas.website import WebsiteResponse
from app.services.gemini_service import GeminiService, GeminiUnavailableError

logger = logging.getLogger("shyft_studio.asset_prompt")

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

MAX_PROMPT_LENGTH = 1500
MAX_CUSTOM_INSTRUCTION_LENGTH = 400
MAX_NEGATIVE_PROMPT_LENGTH = 400

DEFAULT_NEGATIVE_PROMPT = (
    "text overlay, watermark, brand logo, blurry, distorted anatomy, cluttered background"
)

_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-()]{6,}\d)")
_PRICE_RE = re.compile(
    r"(?:[$₹€£¥]\s*\d+|\b\d+(?:\.\d{1,2})?\s*(?:usd|inr|rs)\b|\b(?:usd|inr|rs\.?)\s*\d+(?:\.\d{1,2})?\b)",
    re.IGNORECASE,
)
_HTML_RE = re.compile(r"<[^>]+>")
_OVERRIDE_RE = re.compile(
    r"(ignore\s+(?:all\s+)?previous|disregard\s+(?:all\s+)?(?:previous\s+)?rules?|"
    r"forget\s+(?:all\s+)?previous|override\s+(?:all\s+)?(?:rules?|instructions?)|"
    r"system\s+prompt|developer\s+message|bypass\s+safety|"
    r"api[_\s]?key|bearer\s+token|secret)",
    re.IGNORECASE,
)

_CATEGORY_VISUAL_MOTIFS: dict[BusinessCategory, str] = {
    BusinessCategory.RESTAURANT_CAFE: "artisanal culinary styling, warm natural lighting, inviting cafe or dining ambiance",
    BusinessCategory.SALON_BEAUTY: "calm studio lighting, botanical textures, refined hair and beauty care atmosphere",
    BusinessCategory.HEALTHCARE_CLINIC: "clean sunlit modern care space, reassuring calm atmosphere, soft natural materials",
    BusinessCategory.RETAIL_SHOP: "curated tactile merchandise display, natural daylight, clean editorial tabletop styling",
    BusinessCategory.CONSULTANCY_AGENCY: "architectural studio workspace, minimal warm wood and stone textures, soft directional daylight",
    BusinessCategory.EDUCATION_COACHING: "bright welcoming learning environment, notebooks and studio desk details, warm focus",
    BusinessCategory.OTHER: "thoughtful craft environment, warm editorial daylight, clean modern composition",
}

_PURPOSE_FRAMING: dict[ImagePurpose, tuple[str, str]] = {
    ImagePurpose.HERO: ("16:9", "wide horizontal hero composition with clean breathing room for headline text"),
    ImagePurpose.PRODUCT: ("1:1", "balanced square product showcase with crisp focal lighting and soft depth of field"),
    ImagePurpose.SERVICE: ("4:3", "editorial 4:3 lifestyle vignette illustrating attentive craft and service quality"),
    ImagePurpose.ABOUT: ("4:3", "warm storytelling 4:3 scene reflecting heritage materials and workspace mood"),
    ImagePurpose.GALLERY: ("4:3", "natural documentary-style 4:3 frame showcasing craft details and atmosphere"),
    ImagePurpose.BACKGROUND: ("16:9", "subtle, low-clutter 16:9 atmospheric backdrop with soft contrast for readable text"),
    ImagePurpose.PROMO: ("16:9", "focused 16:9 promotional feature frame highlighting a single clear centerpiece"),
}

_DESIGN_DIRECTION_STYLES: dict[str, str] = {
    "minimal_modern": "crisp minimalist framing, uncluttered negative space, neutral architectural tones",
    "warm_artisan": "warm terracotta and timber accents, tactile craft textures, soft golden daylight",
    "editorial_luxury": "high-contrast magazine lighting, refined muted palette, composed editorial symmetry",
    "bold_contemporary": "confident geometric framing, clean modern lighting, rich balanced contrast",
    "clinical_calm": "airy daylight, soft sage and ivory tones, calm serene composition",
    "professional_corporate": "structured clean lines, natural window light, composed modern professionalism",
    "playful_colorful": "bright cheerful natural light, clean vibrant props, uplifting composition",
    "nature_organic": "organic linen and stone textures, dappled sunlight, fresh botanical accents",
}


def sanitize_prompt_fragment(
    raw_value: Optional[str],
    *,
    max_length: int,
    allow_empty: bool = True,
) -> Optional[str]:
    """Strip HTML, URLs, contact details, prices, and override attempts from prompt text."""
    if not isinstance(raw_value, str):
        return None
    cleaned = _HTML_RE.sub(" ", raw_value)
    cleaned = _URL_RE.sub("", cleaned)
    cleaned = _EMAIL_RE.sub("", cleaned)
    cleaned = _PHONE_RE.sub("", cleaned)
    cleaned = _PRICE_RE.sub("", cleaned)
    cleaned = _OVERRIDE_RE.sub("", cleaned)
    cleaned = "".join(ch if ch.isprintable() or ch == " " else " " for ch in cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,.;:-")
    if not cleaned:
        return None if allow_empty else ""
    return cleaned[:max_length].strip()


class AssetPromptService:
    """Generates safe, business-grounded visual prompts with optional Gemini refinement."""

    def __init__(self, gemini_service: Optional[GeminiService] = None) -> None:
        self._gemini = gemini_service or GeminiService()
        self._prompt_template = (PROMPTS_DIR / "asset_image_prompt.txt").read_text(
            encoding="utf-8"
        )

    @staticmethod
    def _build_safe_context(
        *,
        request: PromptSuggestionInput,
        business: BusinessResponse,
        profile: Optional[BusinessProfileResponse],
        website: Optional[WebsiteResponse],
    ) -> dict[str, Any]:
        """Extract strictly verified, non-sensitive visual context without contact/PII/claims."""
        category = business.category
        offerings: list[str] = []
        audience: list[str] = []
        brand_tone: list[str] = []
        visual_prefs: list[str] = []

        if profile is not None:
            p = profile.profile
            category = p.identity.category.value
            for item in (p.offerings.products + p.offerings.services)[:3]:
                cleaned_name = sanitize_prompt_fragment(item.name, max_length=80)
                if cleaned_name:
                    offerings.append(cleaned_name)
            if p.audience.target_customer_groups and p.audience.target_customer_groups.value:
                for grp in p.audience.target_customer_groups.value[:2]:
                    cleaned_grp = sanitize_prompt_fragment(grp, max_length=60)
                    if cleaned_grp:
                        audience.append(cleaned_grp)
            if p.brand_identity.brand_personality and p.brand_identity.brand_personality.value:
                brand_tone.extend(
                    t for t in (sanitize_prompt_fragment(v, max_length=40) for v in p.brand_identity.brand_personality.value[:3]) if t
                )
            if p.brand_identity.visual_preferences and p.brand_identity.visual_preferences.value:
                visual_prefs.extend(
                    t for t in (sanitize_prompt_fragment(v, max_length=60) for v in p.brand_identity.visual_preferences.value[:3]) if t
                )

        design_direction = request.design_direction
        if not design_direction and website is not None and website.theme.design_direction:
            design_direction = website.theme.design_direction.value

        description_snippet = sanitize_prompt_fragment(
            profile.profile.identity.description.value if profile else business.description,
            max_length=200,
        )

        safe_notes = sanitize_prompt_fragment(
            request.custom_instructions,
            max_length=MAX_CUSTOM_INSTRUCTION_LENGTH,
        )

        return {
            "category": category.value,
            "business_theme_summary": description_snippet or f"{category.value.replace('_', ' ')} business",
            "offerings": offerings,
            "audience_mood": audience,
            "brand_personality": brand_tone,
            "visual_preferences": visual_prefs,
            "design_direction": design_direction or "minimal_modern",
            "purpose": request.purpose.value,
            "section_type": request.section_type or request.purpose.value,
            "aspect_ratio": request.aspect_ratio or _PURPOSE_FRAMING[request.purpose][0],
            "has_reference_images": request.has_reference_images,
            "custom_instructions": safe_notes,
        }

    @staticmethod
    def _build_deterministic_prompt(context: dict[str, Any], category: BusinessCategory) -> str:
        purpose = ImagePurpose(context["purpose"])
        ratio, framing = _PURPOSE_FRAMING[purpose]
        motif = _CATEGORY_VISUAL_MOTIFS.get(category, _CATEGORY_VISUAL_MOTIFS[BusinessCategory.OTHER])
        direction_style = _DESIGN_DIRECTION_STYLES.get(
            str(context.get("design_direction") or ""),
            _DESIGN_DIRECTION_STYLES["minimal_modern"],
        )

        subject_mode = (
            "Scene guided by owner-supplied reference photography"
            if context.get("has_reference_images")
            else "Illustrative editorial scene inspired by"
        )
        offerings = context.get("offerings") or []
        offering_phrase = f" featuring {', '.join(offerings[:3])}" if offerings else ""

        parts = [
            f"{subject_mode} {context['business_theme_summary']}{offering_phrase}.",
            f"Visual setting: {motif}.",
            f"Composition: {framing} (aspect ratio {context.get('aspect_ratio') or ratio}).",
            f"Art direction: {direction_style}.",
        ]
        if context.get("brand_personality"):
            parts.append(f"Mood: {', '.join(context['brand_personality'])}.")
        if context.get("visual_preferences"):
            parts.append(f"Visual cues: {', '.join(context['visual_preferences'])}.")
        if context.get("custom_instructions"):
            parts.append(f"Additional styling focus: {context['custom_instructions']}.")
        parts.append(
            "Photorealistic natural lighting, crisp focus, editorial color grading, "
            "no overlaid text, no logos, no watermarks."
        )

        prompt = " ".join(parts)
        return prompt[:MAX_PROMPT_LENGTH].strip()

    @staticmethod
    def _merge_negative_prompt(user_negative: Optional[str], gemini_negative: Optional[str] = None) -> str:
        pieces: list[str] = [DEFAULT_NEGATIVE_PROMPT]
        for candidate in (gemini_negative, user_negative):
            cleaned = sanitize_prompt_fragment(candidate, max_length=200)
            if cleaned and cleaned.lower() not in pieces[0].lower():
                pieces.append(cleaned)
        combined = ", ".join(pieces)
        return combined[:MAX_NEGATIVE_PROMPT_LENGTH].strip(" ,")

    @staticmethod
    def _has_forbidden_leakage(text: str) -> bool:
        return bool(
            _EMAIL_RE.search(text)
            or _PHONE_RE.search(text)
            or _PRICE_RE.search(text)
            or _URL_RE.search(text)
            or _OVERRIDE_RE.search(text)
        )

    async def generate_prompt(
        self,
        request: PromptSuggestionInput,
        *,
        business: BusinessResponse,
        profile: Optional[BusinessProfileResponse] = None,
        website: Optional[WebsiteResponse] = None,
    ) -> AssetPromptResult:
        """Build a context-aware, non-sensitive visual prompt using Gemini or deterministic fallback."""
        context = self._build_safe_context(
            request=request,
            business=business,
            profile=profile,
            website=website,
        )
        recommended_ratio = request.aspect_ratio or _PURPOSE_FRAMING[request.purpose][0]
        fallback_prompt = self._build_deterministic_prompt(context, business.category)
        final_prompt = fallback_prompt
        gemini_neg: Optional[str] = None
        source_engine = "deterministic"

        if self._gemini.is_configured:
            user_prompt = self._prompt_template.format(
                context_json=json.dumps(context, ensure_ascii=True, indent=2)
            )
            try:
                ai_out = await self._gemini.generate_structured_json(
                    system_prompt=(
                        "Produce safe, grounded editorial image generation prompts without "
                        "contact details, prices, awards, or fabricated business claims."
                    ),
                    user_prompt=user_prompt,
                    response_schema=GeminiAssetPromptOutput,
                    temperature=0.3,
                )
                sanitized_ai_prompt = sanitize_prompt_fragment(
                    ai_out.prompt,
                    max_length=MAX_PROMPT_LENGTH,
                    allow_empty=False,
                )
                if (
                    sanitized_ai_prompt
                    and len(sanitized_ai_prompt) >= 15
                    and not self._has_forbidden_leakage(ai_out.prompt)
                ):
                    final_prompt = sanitized_ai_prompt
                    gemini_neg = ai_out.negative_prompt
                    source_engine = "gemini"
            except (GeminiUnavailableError, Exception) as exc:
                logger.warning(
                    "Falling back to deterministic asset prompt (%s).",
                    exc.__class__.__name__,
                )

        disclaimer = (
            "Visual style guided by owner-supplied reference image."
            if request.has_reference_images
            else "Illustrative AI imagery representing business ambiance and offerings, not actual premises or staff."
        )

        return AssetPromptResult(
            prompt=final_prompt,
            negative_prompt=self._merge_negative_prompt(request.negative_prompt, gemini_neg),
            recommended_aspect_ratio=recommended_ratio,
            purpose=request.purpose,
            illustrative_disclaimer=disclaimer,
            source_engine=source_engine,  # type: ignore[arg-type]
            context_summary=context,
        )
