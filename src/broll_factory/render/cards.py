"""Registro unificado dos 9 tipos de card de B-roll (v0.10)."""

from __future__ import annotations

import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, get_args

from pydantic import BaseModel, Field

from broll_factory.media.ffmpeg import (
    KenBurnsMotion,
    VideoLookEffect,
    VideoTransitionEffect,
)
from broll_factory.render.renderer import (
    HeadlineCardPayload,
    QuoteCardPayload,
    RenderOptions,
    TweetCardPayload,
    render_headline_card,
    render_html_template,
    render_preview_png,
    render_quote_card,
    render_tweet_card,
)
from broll_factory.render.styles_config import (
    ASPECT_DIMENSIONS,
    CARD_STYLE_PRESETS,
    AspectPreset,
    CardEntryEffect,
    CardExitEffect,
    CardHighlightStyle,
    CardMotionEffect,
    CardStyleConfig,
    CardTheme,
    resolve_aspect_dimensions,
)

CardKind = Literal[
    "tweet",
    "headline",
    "quote",
    "stat",
    "comparison",
    "chart",
    "code",
    "list_timeline",
    "social_comment",
]

_TEMPLATES_DIR = Path(__file__).parent / "templates"


class StatCardPayload(BaseModel):
    """Payload do card de número/KPI."""

    label: str
    value: float
    prefix: str = ""
    suffix: str = ""
    decimals: int = Field(default=0, ge=0, le=4)
    delta_text: str = ""
    delta_direction: Literal["up", "down", "neutral"] = "up"
    subtitle: str = ""
    source_label: str = ""
    progress_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    animate_counter: bool = True
    alpha: bool = False
    style: CardStyleConfig | None = None


class ComparisonItem(BaseModel):
    """Uma linha do card de comparação."""

    label: str
    left_value: str
    right_value: str
    winner: Literal["none", "left", "right"] = "none"


class ComparisonCardPayload(BaseModel):
    """Payload do card de comparação/Versus."""

    title: str
    left_title: str
    right_title: str
    items: list[ComparisonItem] = Field(min_length=1, max_length=8)
    subtitle: str = ""
    source_label: str = ""
    highlight_side: Literal["none", "left", "right"] = "none"
    alpha: bool = False
    style: CardStyleConfig | None = None


class ChartBarItem(BaseModel):
    """Uma barra do card de gráfico."""

    label: str
    value: float = Field(ge=0.0)
    display_value: str = ""
    highlighted: bool = False
    color: str = ""


class ChartCardPayload(BaseModel):
    """Payload do card de gráfico de barras."""

    title: str
    items: list[ChartBarItem] = Field(min_length=2, max_length=10)
    chart_orientation: Literal["horizontal", "vertical"] = "horizontal"
    unit: str = ""
    subtitle: str = ""
    source_label: str = ""
    alpha: bool = False
    style: CardStyleConfig | None = None


class CodeCardPayload(BaseModel):
    """Payload do card de código/terminal."""

    code: str
    title: str = "terminal"
    language: Literal["python", "javascript", "bash", "json", "prompt", "text"] = "python"
    highlight_lines: list[int] = Field(default_factory=list)
    output_text: str = ""
    typewriter: bool = True
    show_line_numbers: bool = True
    alpha: bool = False
    style: CardStyleConfig | None = None


class ListTimelineItem(BaseModel):
    """Um item do card de lista/timeline."""

    title: str
    detail: str = ""
    marker: str = ""
    done: bool = False


class ListTimelineCardPayload(BaseModel):
    """Payload do card de lista/checklist/timeline."""

    title: str
    items: list[ListTimelineItem] = Field(min_length=1, max_length=8)
    layout: Literal["checklist", "numbered", "timeline"] = "numbered"
    subtitle: str = ""
    source_label: str = ""
    stagger_reveal: bool = True
    alpha: bool = False
    style: CardStyleConfig | None = None


class SocialCommentCardPayload(BaseModel):
    """Payload do card de comentário/post social."""

    platform: Literal[
        "youtube", "reddit", "linkedin", "github", "callout", "definition"
    ] = "youtube"
    author_name: str
    author_meta: str = ""
    text: str
    highlight_phrase: str | None = None
    likes: int | None = None
    replies_count: int | None = None
    reply_author: str = ""
    reply_text: str = ""
    created_at: str = ""
    alpha: bool = False
    style: CardStyleConfig | None = None


@dataclass(frozen=True)
class CardTemplateInfo:
    """Metadados de um tipo de card no registro unificado."""

    kind: CardKind
    label: str
    description: str
    default_tag: str
    template_name: str
    payload_model: type[BaseModel]
    example: dict[str, Any]


CARD_REGISTRY: dict[CardKind, CardTemplateInfo] = {
    "tweet": CardTemplateInfo(
        kind="tweet",
        label="Tweet / X",
        description="Post estilo rede social com autor, texto e métricas.",
        default_tag="tipo:tweet",
        template_name="tweet_card.html",
        payload_model=TweetCardPayload,
        example={
            "author_name": "Sam Altman",
            "author_handle": "sama",
            "text": "Modelos locais estão ficando mais fortes a cada mês.",
            "highlight_phrase": "mais fortes",
            "likes": 4200,
            "retweets": 310,
        },
    ),
    "headline": CardTemplateInfo(
        kind="headline",
        label="Manchete",
        description="Manchete de artigo/notícia com fonte e subtítulo.",
        default_tag="tipo:headline",
        template_name="headline_card.html",
        payload_model=HeadlineCardPayload,
        example={
            "source_name": "Tech Daily",
            "headline": "O futuro chega mais rápido do que parece",
            "subtitle": "Modelos locais ficam mais fortes a cada mês.",
            "published_at": "15 jan 2026",
            "highlight_phrase": "mais rápido",
        },
    ),
    "quote": CardTemplateInfo(
        kind="quote",
        label="Citação",
        description="Citação com autor, contexto e fonte.",
        default_tag="tipo:quote",
        template_name="quote_card.html",
        payload_model=QuoteCardPayload,
        example={
            "quote": "A melhor forma de prever o futuro é inventá-lo",
            "author": "Alan Kay",
            "context": "Engenheiro de computação",
            "source_label": "entrevista, 1971",
            "highlight_phrase": "inventá-lo",
        },
    ),
    "stat": CardTemplateInfo(
        kind="stat",
        label="Número / KPI",
        description="Número grande animado com delta, barra de progresso e fonte.",
        default_tag="tipo:stat",
        template_name="stat_card.html",
        payload_model=StatCardPayload,
        example={
            "label": "Usuários ativos",
            "value": 128450,
            "delta_text": "12% este mês",
            "delta_direction": "up",
            "subtitle": "Crescimento recorde de assinantes",
            "source_label": "Fonte: relatório interno 2026",
            "progress_pct": 72.0,
        },
    ),
    "comparison": CardTemplateInfo(
        kind="comparison",
        label="Comparação",
        description="Comparativo Antes vs Depois / A vs B com vencedor destacado.",
        default_tag="tipo:comparison",
        template_name="comparison_card.html",
        payload_model=ComparisonCardPayload,
        example={
            "title": "Antes vs Depois",
            "left_title": "Antes",
            "right_title": "Depois",
            "items": [
                {
                    "label": "Tempo de edição",
                    "left_value": "2h",
                    "right_value": "20min",
                    "winner": "right",
                },
                {
                    "label": "Custo mensal",
                    "left_value": "R$ 400",
                    "right_value": "R$ 0",
                    "winner": "right",
                },
                {
                    "label": "Retrabalho",
                    "left_value": "Alto",
                    "right_value": "Baixo",
                    "winner": "right",
                },
            ],
            "subtitle": "Fluxo com automação local",
        },
    ),
    "chart": CardTemplateInfo(
        kind="chart",
        label="Gráfico",
        description="Gráfico de barras horizontais/verticais com crescimento animado.",
        default_tag="tipo:chart",
        template_name="chart_card.html",
        payload_model=ChartCardPayload,
        example={
            "title": "Crescimento mensal",
            "items": [
                {"label": "Jan", "value": 12},
                {"label": "Fev", "value": 19},
                {"label": "Mar", "value": 27},
                {"label": "Abr", "value": 41, "highlighted": True},
            ],
            "subtitle": "Assinantes em milhares",
        },
    ),
    "code": CardTemplateInfo(
        kind="code",
        label="Código / Terminal",
        description="Janela de editor/terminal com syntax highlight seguro e typewriter.",
        default_tag="tipo:code",
        template_name="code_card.html",
        payload_model=CodeCardPayload,
        example={
            "code": "def soma(a, b):\n    return a + b\n\nprint(soma(20, 22))",
            "title": "exemplo.py",
            "language": "python",
            "highlight_lines": [2],
            "output_text": "42",
        },
    ),
    "list_timeline": CardTemplateInfo(
        kind="list_timeline",
        label="Lista / Timeline",
        description="Lista, checklist ou linha do tempo com revelação sequencial.",
        default_tag="tipo:list",
        template_name="list_timeline_card.html",
        payload_model=ListTimelineCardPayload,
        example={
            "title": "Roteiro do vídeo",
            "items": [
                {"title": "Gancho inicial", "detail": "Primeiros 30 segundos", "done": True},
                {"title": "Demonstração", "detail": "Produto em ação"},
                {"title": "Depoimento", "detail": "Cliente real"},
                {"title": "Chamada final", "detail": "Link na descrição"},
            ],
            "layout": "checklist",
        },
    ),
    "social_comment": CardTemplateInfo(
        kind="social_comment",
        label="Comentário Social",
        description="Comentário/post multi-plataforma (YouTube, Reddit, LinkedIn, GitHub).",
        default_tag="tipo:comment",
        template_name="social_comment_card.html",
        payload_model=SocialCommentCardPayload,
        example={
            "platform": "youtube",
            "author_name": "Marina Silva",
            "author_meta": "@marina.dev",
            "text": "Esse fluxo local economizou horas de edição toda semana.",
            "highlight_phrase": "economizou horas",
            "likes": 1284,
            "replies_count": 96,
            "created_at": "há 2 dias",
        },
    ),
}

CARD_EXAMPLES: dict[CardKind, dict[str, Any]] = {
    kind: dict(info.example) for kind, info in CARD_REGISTRY.items()
}

_LEGACY_RENDERERS: dict[str, Callable[..., Any]] = {
    "tweet": render_tweet_card,
    "headline": render_headline_card,
    "quote": render_quote_card,
}


def _validate_payload(
    info: CardTemplateInfo,
    payload: BaseModel | Mapping[str, object],
    style_preset: str | None,
) -> BaseModel:
    if isinstance(payload, BaseModel):
        raw: Mapping[str, object] = payload.model_dump(mode="json")
    elif isinstance(payload, Mapping):
        raw = payload
    else:
        raise ValueError(f"payload inválido para o card {info.kind!r}: {type(payload).__name__}")
    validated = info.payload_model.model_validate(dict(raw))
    if style_preset is not None and getattr(validated, "style", None) is None:
        preset = CARD_STYLE_PRESETS.get(style_preset)
        if preset is None:
            raise ValueError(f"style_preset desconhecido: {style_preset!r}")
        validated = validated.model_copy(update={"style": preset})
    return validated


def _info_for_kind(kind: CardKind) -> CardTemplateInfo:
    info = CARD_REGISTRY.get(kind)
    if info is None:
        raise ValueError(f"kind de card desconhecido: {kind!r}")
    return info


def render_card(
    kind: CardKind,
    payload: BaseModel | Mapping[str, object],
    output_path: Path,
    options: RenderOptions | None = None,
    *,
    style_preset: str | None = None,
    aspect_preset: AspectPreset = "landscape_16_9",
    cancel_event: threading.Event | None = None,
) -> Any:
    """Renderiza um card (9 tipos) para vídeo via registro unificado."""
    info = _info_for_kind(kind)
    validated = _validate_payload(info, payload, style_preset)
    width, height = resolve_aspect_dimensions(aspect_preset)
    if options is None:
        resolved_options = RenderOptions(width=width, height=height)
    elif aspect_preset != "landscape_16_9":
        # Proporção explícita vence as dimensões default do options
        # (fps/duração/encoder do options são preservados).
        resolved_options = options.model_copy(
            update={"width": width, "height": height}
        )
    else:
        resolved_options = options
    legacy_renderer = _LEGACY_RENDERERS.get(kind)
    if legacy_renderer is not None:
        validated_any: Any = validated
        return legacy_renderer(validated_any, Path(output_path), resolved_options)
    data: dict[str, object] = validated.model_dump(mode="json")
    return render_html_template(
        _TEMPLATES_DIR / info.template_name,
        data,
        Path(output_path),
        resolved_options,
        cancel_event,
    )


def preview_card_png(
    kind: CardKind,
    payload: BaseModel | Mapping[str, object],
    output_png: Path,
    *,
    sample_t: float = 0.5,
    style_preset: str | None = None,
    aspect_preset: AspectPreset = "landscape_16_9",
    alpha: bool | None = None,
) -> Path:
    """Gera PNG de preview de um card em ``sample_t`` (barato)."""
    info = _info_for_kind(kind)
    validated = _validate_payload(info, payload, style_preset)
    width, height = resolve_aspect_dimensions(aspect_preset)
    style = getattr(validated, "style", None)
    if alpha is not None:
        effective_alpha = bool(alpha)
    else:
        effective_alpha = bool(
            getattr(validated, "alpha", False)
            or (style is not None and style.alpha)
        )
    data: dict[str, object] = validated.model_dump(mode="json")
    data["alpha"] = effective_alpha
    return render_preview_png(
        _TEMPLATES_DIR / info.template_name,
        data,
        Path(output_png),
        width=width,
        height=height,
        sample_t=sample_t,
        alpha=effective_alpha,
    )


def get_card_catalog(
    custom_presets: Mapping[str, CardStyleConfig] | None = None,
) -> dict[str, object]:
    """Catálogo completo: 9 cards, presets, efeitos, looks e proporções."""
    presets: dict[str, object] = {
        name: preset.model_dump(mode="json")
        for name, preset in CARD_STYLE_PRESETS.items()
    }
    if custom_presets:
        for name, preset in custom_presets.items():
            presets[name] = preset.model_dump(mode="json")
    return {
        "cards": [
            {
                "kind": info.kind,
                "label": info.label,
                "description": info.description,
                "default_tag": info.default_tag,
                "example": dict(info.example),
            }
            for info in CARD_REGISTRY.values()
        ],
        "style_presets": presets,
        "themes": list(get_args(CardTheme)),
        "entry_effects": list(get_args(CardEntryEffect)),
        "exit_effects": list(get_args(CardExitEffect)),
        "motion_effects": list(get_args(CardMotionEffect)),
        "highlight_styles": list(get_args(CardHighlightStyle)),
        "look_effects": list(get_args(VideoLookEffect)),
        "transition_effects": list(get_args(VideoTransitionEffect)),
        "ken_burns_motions": list(get_args(KenBurnsMotion)),
        "aspects": {
            name: [int(w), int(h)] for name, (w, h) in ASPECT_DIMENSIONS.items()
        },
    }
