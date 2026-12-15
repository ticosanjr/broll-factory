"""Configuração unificada de estilo/efeitos dos cards de B-roll (v0.10)."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

CardTheme = Literal["dark", "light", "midnight", "slate", "paper", "neon", "glass"]
CardBackgroundStyle = Literal["radial", "mesh", "grid", "dots", "solid", "transparent"]
CardFontFamily = Literal["sans", "serif", "mono", "editorial"]
CardCornerRadius = Literal["sharp", "rounded", "pill"]
CardShadowIntensity = Literal["none", "soft", "deep", "glow"]
CardEntryEffect = Literal[
    "pop_back",
    "slide_up",
    "slide_left",
    "slide_right",
    "fade_scale",
    "flip_in",
    "blur_reveal",
    "typewriter",
    "none",
]
CardExitEffect = Literal["none", "fade_out", "slide_down", "zoom_out"]
CardMotionEffect = Literal[
    "gentle_float",
    "zoom_in",
    "zoom_out",
    "pan_left",
    "pan_right",
    "tilt_3d",
    "breathe",
    "ken_burns_subtle",
    "static",
    "center",
]
CardHighlightStyle = Literal["marker", "underline", "box", "glow"]
AspectPreset = Literal["landscape_16_9", "portrait_9_16", "square_1_1"]

ASPECT_DIMENSIONS: dict[AspectPreset, tuple[int, int]] = {
    "landscape_16_9": (1920, 1080),
    "portrait_9_16": (1080, 1920),
    "square_1_1": (1080, 1080),
}

_ACCENT_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


class CardStyleConfig(BaseModel):
    """Customização visual completa de um card (tema, fundo, efeitos)."""

    theme: CardTheme = "dark"
    accent_color: str = "#1d9bf0"
    background_style: CardBackgroundStyle = "radial"
    font_family: CardFontFamily = "sans"
    corner_radius: CardCornerRadius = "rounded"
    shadow_intensity: CardShadowIntensity = "deep"
    entry_effect: CardEntryEffect = "pop_back"
    exit_effect: CardExitEffect = "none"
    motion_effect: CardMotionEffect = "gentle_float"
    highlight_style: CardHighlightStyle = "marker"
    border_glow: bool = False
    badge_label: str = Field(default="", max_length=48)
    watermark_text: str = Field(default="", max_length=48)
    alpha: bool = False

    @field_validator("accent_color", mode="before")
    @classmethod
    def _validate_accent_color(cls, value: object) -> str:
        text = str(value or "")
        if not _ACCENT_COLOR_RE.match(text):
            raise ValueError(f"accent_color inválido: {value!r} (esperado #RRGGBB)")
        return text.lower()


CARD_STYLE_PRESETS: dict[str, CardStyleConfig] = {
    "tech_dark": CardStyleConfig(
        theme="dark",
        accent_color="#1d9bf0",
        background_style="radial",
        font_family="sans",
        corner_radius="rounded",
        shadow_intensity="deep",
        entry_effect="pop_back",
        motion_effect="gentle_float",
        highlight_style="marker",
    ),
    "editorial_light": CardStyleConfig(
        theme="light",
        accent_color="#b45309",
        background_style="solid",
        font_family="serif",
        corner_radius="rounded",
        shadow_intensity="soft",
        entry_effect="fade_scale",
        motion_effect="static",
        highlight_style="underline",
    ),
    "ai_neon": CardStyleConfig(
        theme="midnight",
        accent_color="#a855f7",
        background_style="mesh",
        font_family="mono",
        corner_radius="pill",
        shadow_intensity="glow",
        entry_effect="blur_reveal",
        motion_effect="breathe",
        highlight_style="glow",
        border_glow=True,
    ),
    "minimal_paper": CardStyleConfig(
        theme="paper",
        accent_color="#111827",
        background_style="solid",
        font_family="serif",
        corner_radius="sharp",
        shadow_intensity="none",
        entry_effect="fade_scale",
        motion_effect="static",
        highlight_style="underline",
    ),
    "cinematic_slate": CardStyleConfig(
        theme="slate",
        accent_color="#38bdf8",
        background_style="grid",
        font_family="sans",
        corner_radius="rounded",
        shadow_intensity="deep",
        entry_effect="slide_up",
        motion_effect="ken_burns_subtle",
        highlight_style="box",
    ),
    "glass_dark": CardStyleConfig(
        theme="glass",
        accent_color="#22d3ee",
        background_style="transparent",
        font_family="sans",
        corner_radius="pill",
        shadow_intensity="glow",
        entry_effect="fade_scale",
        motion_effect="gentle_float",
        highlight_style="glow",
        border_glow=True,
    ),
    "alert_amber": CardStyleConfig(
        theme="midnight",
        accent_color="#f59e0b",
        background_style="dots",
        font_family="sans",
        corner_radius="rounded",
        shadow_intensity="deep",
        entry_effect="pop_back",
        motion_effect="zoom_in",
        highlight_style="marker",
    ),
}


def resolve_aspect_dimensions(aspect: AspectPreset) -> tuple[int, int]:
    """Retorna ``(width, height)`` de um preset de proporção (fail-closed)."""
    dimensions = ASPECT_DIMENSIONS.get(aspect)
    if dimensions is None:
        raise ValueError(f"aspect_preset inválido: {aspect!r}")
    return dimensions
