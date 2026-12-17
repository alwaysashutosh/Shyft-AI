"""Curated registry of verified KIE AI image generation models and indicative pricing."""

from dataclasses import dataclass, field
from typing import Literal, Optional

from app.core.exceptions import AppException
from app.schemas.image_generation import KieCreditEstimate, KieModelMetadata

USD_PER_KIE_CREDIT = 0.005


@dataclass(frozen=True)
class KieModelSpec:
    """Internal definition of a curated KIE model and its verified parameters."""

    model_id: str
    display_name: str
    enabled: bool
    supported_modes: tuple[str, ...]
    supported_aspect_ratios: tuple[str, ...]
    aspect_ratios_verified: bool
    min_input_images: Optional[int]
    max_input_images: Optional[int]
    supported_qualities: tuple[str, ...]
    supported_output_formats: tuple[str, ...]
    pricing_confidence: Literal["indicative_verified", "unknown"]
    estimated_credits_by_quality: dict[str, float] = field(default_factory=dict)
    default_quality: Optional[str] = None
    default_aspect_ratio: Optional[str] = None
    default_output_format: Optional[str] = None
    extra_input_image_credits: Optional[float] = None
    max_prompt_length: int = 2000
    notes: str = ""

    @property
    def pricing_available(self) -> bool:
        return (
            self.pricing_confidence != "unknown"
            and len(self.estimated_credits_by_quality) > 0
        )

    def to_metadata(self) -> KieModelMetadata:
        return KieModelMetadata(
            model_id=self.model_id,
            display_name=self.display_name,
            enabled=self.enabled and self.pricing_available,
            supported_modes=list(self.supported_modes),
            supported_aspect_ratios=list(self.supported_aspect_ratios),
            aspect_ratios_verified=self.aspect_ratios_verified,
            min_input_images=self.min_input_images,
            max_input_images=self.max_input_images,
            supported_qualities=list(self.supported_qualities),
            supported_output_formats=list(self.supported_output_formats),
            pricing_available=self.pricing_available,
            pricing_confidence=self.pricing_confidence,
            estimated_credits_by_quality=dict(self.estimated_credits_by_quality),
            extra_input_image_credits=self.extra_input_image_credits,
            constraints={
                "max_prompt_length": self.max_prompt_length,
                "default_quality": self.default_quality,
                "default_aspect_ratio": self.default_aspect_ratio,
                "default_output_format": self.default_output_format,
                "notes": self.notes,
            },
        )


_CURATED_MODELS: tuple[KieModelSpec, ...] = (
    KieModelSpec(
        model_id="seedream/5-pro-text-to-image",
        display_name="Seedream 5.0 Pro (Text to Image)",
        enabled=True,
        supported_modes=("text_to_image",),
        supported_aspect_ratios=("1:1", "4:3", "3:4", "16:9", "9:16", "2:3", "3:2", "21:9"),
        aspect_ratios_verified=True,
        min_input_images=0,
        max_input_images=0,
        supported_qualities=("Basic", "High"),
        supported_output_formats=("PNG", "JPEG"),
        pricing_confidence="indicative_verified",
        estimated_credits_by_quality={"Basic": 7.0, "High": 14.0},
        default_quality="Basic",
        default_aspect_ratio="16:9",
        default_output_format="PNG",
        notes="Basic maps to 1K resolution; High maps to 2K resolution.",
    ),
    KieModelSpec(
        model_id="seedream/5-pro-image-to-image",
        display_name="Seedream 5.0 Pro (Image to Image)",
        enabled=True,
        supported_modes=("image_to_image",),
        supported_aspect_ratios=("1:1", "4:3", "3:4", "16:9", "9:16", "2:3", "3:2", "21:9"),
        aspect_ratios_verified=True,
        min_input_images=1,
        max_input_images=1,
        supported_qualities=("Basic", "High"),
        supported_output_formats=("PNG", "JPEG"),
        pricing_confidence="indicative_verified",
        estimated_credits_by_quality={"Basic": 7.0, "High": 14.0},
        default_quality="Basic",
        default_aspect_ratio="16:9",
        default_output_format="PNG",
        extra_input_image_credits=0.5,
        notes="First reference input is free per docs; additional input surcharge is 0.5 credits.",
    ),
    KieModelSpec(
        model_id="google/nano-banana",
        display_name="Nano Banana (Standard)",
        enabled=True,
        supported_modes=("text_to_image",),
        supported_aspect_ratios=(
            "1:1",
            "9:16",
            "16:9",
            "3:4",
            "4:3",
            "3:2",
            "2:3",
            "5:4",
            "4:5",
            "21:9",
            "auto",
        ),
        aspect_ratios_verified=True,
        min_input_images=0,
        max_input_images=0,
        supported_qualities=("standard",),
        supported_output_formats=("png", "jpeg"),
        pricing_confidence="indicative_verified",
        estimated_credits_by_quality={"standard": 4.0},
        default_quality="standard",
        default_aspect_ratio="16:9",
        default_output_format="png",
        notes="Standard Gemini-backed image generation tier.",
    ),
    KieModelSpec(
        model_id="gpt-image-2",
        display_name="GPT Image 2",
        enabled=False,
        supported_modes=("text_to_image",),
        supported_aspect_ratios=(),
        aspect_ratios_verified=False,
        min_input_images=None,
        max_input_images=None,
        supported_qualities=("1K", "2K", "4K"),
        supported_output_formats=(),
        pricing_confidence="indicative_verified",
        estimated_credits_by_quality={"1K": 6.0, "2K": 10.0, "4K": 16.0},
        default_quality="1K",
        notes="Disabled pending verification of complete aspect_ratio and output constraints.",
    ),
    KieModelSpec(
        model_id="gpt-image-1.5",
        display_name="GPT Image 1.5",
        enabled=False,
        supported_modes=("text_to_image",),
        supported_aspect_ratios=(),
        aspect_ratios_verified=False,
        min_input_images=None,
        max_input_images=None,
        supported_qualities=("medium", "high"),
        supported_output_formats=(),
        pricing_confidence="indicative_verified",
        estimated_credits_by_quality={"medium": 4.0, "high": 22.0},
        default_quality="medium",
        notes="Disabled pending verification of aspect_ratio and input parameter schema.",
    ),
    KieModelSpec(
        model_id="flux-2/pro-image-to-image",
        display_name="Flux 2 Pro (Image to Image)",
        enabled=False,
        supported_modes=("image_to_image",),
        supported_aspect_ratios=(),
        aspect_ratios_verified=False,
        min_input_images=1,
        max_input_images=None,
        supported_qualities=(),
        supported_output_formats=(),
        pricing_confidence="unknown",
        estimated_credits_by_quality={},
        notes="Disabled: credit pricing could not be verified from KIE documentation.",
    ),
)

_MODEL_MAP: dict[str, KieModelSpec] = {spec.model_id: spec for spec in _CURATED_MODELS}


class KieModelRegistry:
    """Read-only lookup, validation, and indicative pricing estimation for curated models."""

    @staticmethod
    def list_models(*, include_disabled: bool = True) -> list[KieModelMetadata]:
        """Return safe model metadata without internal provider configuration or credentials."""
        specs = _CURATED_MODELS if include_disabled else [m for m in _CURATED_MODELS if m.enabled and m.pricing_available]
        return [spec.to_metadata() for spec in specs]

    @staticmethod
    def get_spec(model_id: str) -> KieModelSpec:
        """Look up a curated model specification or fail with 422."""
        cleaned = (model_id or "").strip()
        spec = _MODEL_MAP.get(cleaned)
        if spec is None:
            raise AppException(
                message="Selected image generation model is not supported.",
                status_code=422,
                code="UNKNOWN_GENERATION_MODEL",
            )
        return spec

    @classmethod
    def get_model(cls, model_id: str) -> KieModelMetadata:
        """Return public/internal metadata for a curated model."""
        return cls.get_spec(model_id).to_metadata()

    @classmethod
    def validate_model_for_generation(
        cls,
        model_id: str,
        *,
        mode: Optional[str] = None,
        aspect_ratio: Optional[str] = None,
        quality: Optional[str] = None,
        output_format: Optional[str] = None,
        input_image_count: int = 0,
    ) -> KieModelSpec:
        """Ensure model is enabled, priced, and compatible with requested parameters."""
        spec = cls.get_spec(model_id)

        if not spec.pricing_available:
            raise AppException(
                message="Pricing for this model is unavailable, so paid generation is disabled.",
                status_code=422,
                code="PRICING_UNAVAILABLE",
            )
        if not spec.enabled:
            raise AppException(
                message="The selected image generation model is currently disabled.",
                status_code=422,
                code="MODEL_DISABLED",
            )

        if mode and mode not in spec.supported_modes:
            raise AppException(
                message=f"Model '{spec.model_id}' does not support generation mode '{mode}'.",
                status_code=422,
                code="INVALID_GENERATION_PARAMETERS",
            )

        if aspect_ratio is not None:
            if not spec.aspect_ratios_verified or aspect_ratio not in spec.supported_aspect_ratios:
                raise AppException(
                    message=f"Aspect ratio '{aspect_ratio}' is not supported for '{spec.model_id}'.",
                    status_code=422,
                    code="INVALID_GENERATION_PARAMETERS",
                )

        if quality is not None and spec.supported_qualities:
            if quality not in spec.supported_qualities:
                raise AppException(
                    message=f"Quality tier '{quality}' is not supported for '{spec.model_id}'.",
                    status_code=422,
                    code="INVALID_GENERATION_PARAMETERS",
                )

        if output_format is not None and spec.supported_output_formats:
            allowed_formats_lower = {fmt.lower() for fmt in spec.supported_output_formats}
            if output_format.lower() not in allowed_formats_lower:
                raise AppException(
                    message=f"Output format '{output_format}' is not supported for '{spec.model_id}'.",
                    status_code=422,
                    code="INVALID_GENERATION_PARAMETERS",
                )

        if spec.min_input_images is not None and input_image_count < spec.min_input_images:
            raise AppException(
                message=f"Model '{spec.model_id}' requires at least {spec.min_input_images} input image(s).",
                status_code=422,
                code="INVALID_GENERATION_PARAMETERS",
            )
        if spec.max_input_images is not None and input_image_count > spec.max_input_images:
            raise AppException(
                message=f"Model '{spec.model_id}' supports at most {spec.max_input_images} input image(s).",
                status_code=422,
                code="INVALID_GENERATION_PARAMETERS",
            )

        return spec

    @classmethod
    def estimate_credits(
        cls,
        model_id: str,
        *,
        quality: Optional[str] = None,
        input_image_count: int = 0,
    ) -> KieCreditEstimate:
        """Compute an indicative credit estimate using centralized pricing rules."""
        spec = cls.validate_model_for_generation(
            model_id,
            quality=quality,
            input_image_count=input_image_count,
        )
        chosen_quality = quality or spec.default_quality or next(iter(spec.estimated_credits_by_quality))
        base_credits = spec.estimated_credits_by_quality.get(chosen_quality)
        if base_credits is None:
            raise AppException(
                message=f"Indicative pricing is unavailable for quality '{chosen_quality}'.",
                status_code=422,
                code="PRICING_UNAVAILABLE",
            )

        extra_credits = 0.0
        if input_image_count > 1 and spec.extra_input_image_credits:
            extra_credits = (input_image_count - 1) * spec.extra_input_image_credits

        total_credits = round(base_credits + extra_credits, 4)
        return KieCreditEstimate(
            model_id=spec.model_id,
            quality=chosen_quality,
            input_image_count=input_image_count,
            estimated_credits=total_credits,
            estimated_usd=round(total_credits * USD_PER_KIE_CREDIT, 4),
            pricing_confidence="indicative_verified",
        )
