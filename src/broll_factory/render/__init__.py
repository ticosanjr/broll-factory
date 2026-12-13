"""Renderização determinística HTML → vídeo (Playwright)."""

from broll_factory.render.renderer import (
    RenderOptions,
    RenderTemplateError,
    Site3DPayload,
    TweetCardPayload,
    render_html_template,
    render_site_3d,
    render_tweet_card,
)

__all__ = [
    "RenderOptions",
    "RenderTemplateError",
    "Site3DPayload",
    "TweetCardPayload",
    "render_html_template",
    "render_site_3d",
    "render_tweet_card",
]
