"""Motor determinístico HTML → vídeo via Playwright (frame a frame)."""

from __future__ import annotations

import base64
import json
import mimetypes
from collections.abc import Iterator
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel

from broll_factory.media.ffmpeg import (
    AlphaFormat,
    MediaInfo,
    VideoEncoder,
    encode_png_stream,
)

TweetTheme = Literal["dark", "light"]


class RenderTemplateError(RuntimeError):
    """Template inválido, contrato JS ausente ou Chromium indisponível."""


class TweetCardPayload(BaseModel):
    """Payload do template de card de Tweet."""

    author_name: str
    author_handle: str
    text: str
    created_at: str = ""
    verified: bool = True
    avatar_data_uri: str | None = None
    media_data_uri: str | None = None
    highlight_phrase: str | None = None
    likes: int | None = None
    retweets: int | None = None
    theme: TweetTheme = "dark"
    alpha: bool = False


class Site3DPayload(BaseModel):
    """Payload do template de site em perspectiva 3D."""

    screenshot_path: Path
    title: str = ""
    url_label: str = ""
    scroll_start_pct: float = 0.0
    scroll_end_pct: float = 0.65
    tilt_x_deg: float = 6.0
    tilt_y_deg: float = -12.0
    alpha: bool = False


class RenderOptions(BaseModel):
    """Opções de renderização/encode."""

    width: int = 1920
    height: int = 1080
    fps: int = 30
    duration_sec: float = 5.0
    alpha: bool = False
    alpha_format: AlphaFormat = "webm"
    encoder: VideoEncoder = "auto"


_TEMPLATES_DIR = Path(__file__).parent / "templates"
_TWEET_TEMPLATE = _TEMPLATES_DIR / "tweet_card.html"
_SITE_TEMPLATE = _TEMPLATES_DIR / "site_3d.html"


def _validate_options(options: RenderOptions) -> int:
    if options.duration_sec <= 0 or options.fps <= 0:
        raise ValueError("duration_sec e fps devem ser > 0")
    if options.width <= 0 or options.height <= 0:
        raise ValueError("width e height devem ser > 0")
    total_frames = int(round(options.duration_sec * options.fps))
    if total_frames < 1:
        raise ValueError("duration_sec * fps deve resultar em ao menos 1 frame")
    return total_frames


def _data_uri_for_file(path: Path) -> str:
    mime, _encoding = mimetypes.guess_type(str(path))
    if mime is None or not mime.startswith("image/"):
        mime = "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _ensure_data_uri(value: str | None) -> str | None:
    """Converte imagem local/externa para data URI (offline, sem CORS)."""
    if value is None or not value.strip():
        return None
    uri = value.strip()
    if uri.startswith("data:"):
        return uri
    if uri.startswith(("http://", "https://")):
        try:
            response = httpx.get(uri, timeout=10.0, follow_redirects=True)
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            mime = content_type.split(";")[0].strip()
            if not mime.startswith("image/"):
                return None
            encoded = base64.b64encode(response.content).decode("ascii")
            return f"data:{mime};base64,{encoded}"
        except Exception:  # avatar/mídia opcional: falha não bloqueia o render
            return None
    local = Path(uri)
    if local.exists():
        return _data_uri_for_file(local)
    return uri


def render_html_template(
    template_path: Path,
    payload: dict[str, object],
    output_path: Path,
    options: RenderOptions,
) -> MediaInfo:
    """Renderiza um template HTML para vídeo, frame a frame, via Chromium."""
    template = Path(template_path)
    destination = Path(output_path)
    if not template.exists():
        raise FileNotFoundError(f"template não encontrado: {template}")
    total_frames = _validate_options(options)
    effective_alpha = bool(options.alpha)

    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RenderTemplateError(
            "Playwright não instalado; instale com 'pip install playwright' "
            "e 'playwright install chromium'"
        ) from exc

    payload_for_template: dict[str, object] = dict(payload)
    payload_for_template.setdefault("alpha", effective_alpha)
    payload_json = json.dumps(payload_for_template, ensure_ascii=False, default=str)

    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as driver:
            try:
                browser = driver.chromium.launch()
            except Exception as exc:
                raise RenderTemplateError(
                    "falha ao iniciar o Chromium do Playwright; execute "
                    "'playwright install chromium': " + str(exc)
                ) from exc
            try:
                with browser.new_context(
                    viewport={"width": options.width, "height": options.height},
                    device_scale_factor=1,
                ) as context, context.new_page() as page:
                    try:
                        page.goto(template.resolve().as_uri(), wait_until="load")
                        has_init = bool(
                            page.evaluate(
                                "typeof window.__initTemplate === 'function'"
                            )
                        )
                        has_render = bool(
                            page.evaluate(
                                "typeof window.__renderFrame === 'function'"
                            )
                        )
                        if not has_init or not has_render:
                            raise RenderTemplateError(
                                "template sem o contrato JS obrigatório "
                                "(__initTemplate/__renderFrame): " + str(template)
                            )
                        init_result = page.evaluate(
                            "(json) => window.__initTemplate(JSON.parse(json))",
                            payload_json,
                        )
                    except RenderTemplateError:
                        raise
                    except PlaywrightError as exc:
                        raise RenderTemplateError(
                            f"falha ao carregar/inicializar template: {exc}"
                        ) from exc
                    if init_result is not True:
                        raise RenderTemplateError(
                            "__initTemplate não retornou true: " + str(template)
                        )

                    def frame_pngs() -> Iterator[bytes]:
                        for index in range(total_frames):
                            try:
                                page.evaluate(
                                    "([i, n]) => window.__renderFrame(i, n)",
                                    [index, total_frames],
                                )
                                png = page.screenshot(
                                    type="png", omit_background=effective_alpha
                                )
                            except PlaywrightError as exc:
                                raise RenderTemplateError(
                                    f"falha ao renderizar frame {index}: {exc}"
                                ) from exc
                            yield bytes(png)

                    return encode_png_stream(
                        frame_pngs(),
                        destination,
                        fps=options.fps,
                        alpha=effective_alpha,
                        alpha_format=options.alpha_format,
                        encoder=options.encoder,
                    )
            finally:
                browser.close()
    except RenderTemplateError:
        raise
    return _fail_unreachable()


def _fail_unreachable() -> MediaInfo:
    raise RenderTemplateError("renderização concluída sem resultado")


def _effective_options(
    payload_alpha: bool, options: RenderOptions | None
) -> tuple[RenderOptions, bool]:
    resolved = RenderOptions(alpha=payload_alpha) if options is None else options
    _validate_options(resolved)
    return resolved, bool(payload_alpha or resolved.alpha)


def render_tweet_card(
    payload: TweetCardPayload,
    output_path: Path,
    options: RenderOptions | None = None,
) -> MediaInfo:
    """Renderiza um card de Tweet (MP4 ou WebM/MOV com alpha)."""
    resolved, effective_alpha = _effective_options(payload.alpha, options)
    data: dict[str, object] = payload.model_dump(mode="json")
    data["avatar_data_uri"] = _ensure_data_uri(payload.avatar_data_uri)
    data["media_data_uri"] = _ensure_data_uri(payload.media_data_uri)
    data["alpha"] = effective_alpha
    encode_options = resolved.model_copy(update={"alpha": effective_alpha})
    return render_html_template(_TWEET_TEMPLATE, data, Path(output_path), encode_options)


def render_site_3d(
    payload: Site3DPayload,
    output_path: Path,
    options: RenderOptions | None = None,
) -> MediaInfo:
    """Renderiza uma página web em perspectiva 3D com scroll suave."""
    screenshot = Path(payload.screenshot_path)
    if not screenshot.exists():
        raise FileNotFoundError(f"screenshot não encontrado: {screenshot}")
    if not (0.0 <= payload.scroll_start_pct <= 1.0):
        raise ValueError("scroll_start_pct deve estar entre 0 e 1")
    if not (0.0 <= payload.scroll_end_pct <= 1.0):
        raise ValueError("scroll_end_pct deve estar entre 0 e 1")
    if payload.scroll_end_pct < payload.scroll_start_pct:
        raise ValueError("scroll_end_pct deve ser >= scroll_start_pct")
    resolved, effective_alpha = _effective_options(payload.alpha, options)
    data: dict[str, object] = {
        "screenshot_data_uri": _data_uri_for_file(screenshot),
        "title": payload.title,
        "url_label": payload.url_label or payload.title,
        "scroll_start_pct": float(payload.scroll_start_pct),
        "scroll_end_pct": float(payload.scroll_end_pct),
        "tilt_x_deg": float(payload.tilt_x_deg),
        "tilt_y_deg": float(payload.tilt_y_deg),
        "alpha": effective_alpha,
    }
    encode_options = resolved.model_copy(update={"alpha": effective_alpha})
    return render_html_template(_SITE_TEMPLATE, data, Path(output_path), encode_options)


__all__ = [
    "RenderOptions",
    "RenderTemplateError",
    "Site3DPayload",
    "TweetCardPayload",
    "TweetTheme",
    "render_html_template",
    "render_site_3d",
    "render_tweet_card",
]
