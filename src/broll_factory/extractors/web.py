"""Captura limpa de sites e imagens grandes via Playwright."""

from __future__ import annotations

import base64
import contextlib
import io
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field

from broll_factory.http_utils import build_http_client, request_with_retry

_MAX_HEIGHT_PX = 8000
_VIEWPORT_WIDTH = 1920
_VIEWPORT_HEIGHT = 1080
_HIDE_CSS = """
html, body { overflow: auto !important; overflow-y: auto !important; height: auto !important; }
[id*="cookie"], [class*="cookie"], [id*="consent"], [class*="consent"],
[aria-label*="cookie" i], [id*="onetrust"], [class*="onetrust"],
[id*="didomi"], [class*="didomi"], [id*="cmp"], [class*="modal-backdrop"] {
  display: none !important;
}
"""
_SUFFIX_BY_FORMAT = {
    "PNG": ".png",
    "JPEG": ".jpg",
    "WEBP": ".webp",
    "GIF": ".gif",
}


class WebCaptureError(RuntimeError):
    """Falha ao capturar um site com o Playwright."""


class WebCaptureResult(BaseModel):
    """Resultado de uma captura de site."""

    url: str
    title: str
    screenshot_path: Path
    extracted_images: list[Path] = Field(default_factory=list)


def _validate_http_url(url: str) -> str:
    candidate = str(url).strip()
    parsed = urlparse(candidate)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(
            f"URL inválida para captura (apenas http/https): {url!r}"
        )
    return candidate


def _slug_for_url(url: str) -> str:
    parsed = urlparse(url)
    raw = f"{parsed.netloc}{parsed.path}".strip("/")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", raw).strip("-").lower()
    return slug[:80] or "website"


def _save_image_bytes(
    content: bytes, output_dir: Path, index: int, min_width: int
) -> Path | None:
    if not content:
        return None
    try:
        with Image.open(io.BytesIO(content)) as image:
            image.load()
            fmt = str(image.format or "PNG")
            transposed = ImageOps.exif_transpose(image)
            width = int(transposed.size[0])
    except (UnidentifiedImageError, OSError, ValueError):
        return None
    if width < min_width:
        return None
    suffix = _SUFFIX_BY_FORMAT.get(fmt.upper(), ".png")
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"image_{index:02d}{suffix}"
    target.write_bytes(content)
    return target


def extract_large_images(
    page_images: Sequence[Mapping[str, object]],
    output_dir: Path,
    min_image_width: int = 800,
    max_images: int = 5,
    max_image_bytes: int = 15 * 1024 * 1024,
) -> list[Path]:
    """Baixa/decodifica imagens elegíveis (lista vinda da página) como arquivos."""
    destination_dir = Path(output_dir)
    results: list[Path] = []
    with contextlib.ExitStack() as stack:
        client: httpx.Client | None = None
        for item in page_images:
            if len(results) >= max_images:
                break
            src_obj = item.get("src")
            if not isinstance(src_obj, str) or not src_obj.strip():
                continue
            src = src_obj.strip()
            natural_width = item.get("naturalWidth", item.get("natural_width"))
            if isinstance(natural_width, (int, float)) and int(natural_width) < min_image_width:
                continue
            content: bytes | None = None
            if src.startswith("data:"):
                header, comma, payload = src.partition(",")
                if comma and ";base64" in header:
                    try:
                        content = base64.b64decode(payload, validate=False)
                    except ValueError:
                        continue
                    if len(content) > int(max_image_bytes):
                        continue
            elif src.startswith(("http://", "https://")):
                if client is None:
                    client = stack.enter_context(build_http_client(timeout=15.0))
                try:
                    response = request_with_retry(client, src)
                except httpx.HTTPError:
                    continue
                if response.status_code != 200:
                    continue
                length_header = response.headers.get("content-length")
                if length_header is not None:
                    try:
                        if int(length_header) > int(max_image_bytes):
                            continue
                    except ValueError:
                        pass
                content = response.content
                if len(content) > int(max_image_bytes):
                    continue
            else:
                continue
            if content is None:
                continue
            saved = _save_image_bytes(
                content, destination_dir, len(results) + 1, min_image_width
            )
            if saved is not None:
                results.append(saved)
    return results


def _warmup_lazy_images(page: Any) -> None:
    """Rola a página para disparar lazy-load e volta ao topo (best-effort)."""
    try:
        height_value = page.evaluate("document.documentElement.scrollHeight")
        scroll_height = int(height_value) if isinstance(height_value, (int, float)) else 0
        target = min(scroll_height, _MAX_HEIGHT_PX)
        position = 0
        for _step in range(4):
            position += _VIEWPORT_HEIGHT
            page.evaluate(f"window.scrollTo(0, {int(position)})")
            page.wait_for_timeout(250)
            if position >= target:
                break
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(1500)
    except Exception:
        return


def capture_website(
    url: str,
    output_dir: Path,
    extract_images: bool = False,
    min_image_width: int = 800,
    max_images: int = 5,
    timeout_ms: int = 25000,
) -> WebCaptureResult:
    """Captura um site em tela cheia (Playwright), ocultando banners de cookie."""
    target_url = _validate_http_url(url)
    if timeout_ms <= 0:
        raise ValueError("timeout_ms deve ser > 0")
    if max_images < 0 or min_image_width < 0:
        raise ValueError("max_images e min_image_width devem ser >= 0")
    destination_dir = Path(output_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    screenshot_path = destination_dir / f"{_slug_for_url(target_url)}.png"

    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise WebCaptureError(
            "Playwright não instalado; execute 'pip install playwright' e "
            "'playwright install chromium'"
        ) from exc

    try:
        with sync_playwright() as driver:
            try:
                browser = driver.chromium.launch()
            except Exception as exc:
                raise WebCaptureError(
                    "falha ao iniciar o Chromium; execute "
                    "'playwright install chromium': " + str(exc)
                ) from exc
            try:
                with browser.new_context(
                    viewport={"width": _VIEWPORT_WIDTH, "height": _VIEWPORT_HEIGHT},
                    device_scale_factor=1,
                ) as context, context.new_page() as page:
                    page.goto(target_url, wait_until="load", timeout=timeout_ms)
                    page.add_style_tag(content=_HIDE_CSS)
                    _warmup_lazy_images(page)
                    title = str(page.title() or "")
                    page_image_infos: list[Mapping[str, object]] = []
                    if extract_images:
                        raw_images = page.evaluate(
                            """() => Array.from(document.images).map((img) => ({
                                src: img.currentSrc || img.src,
                                naturalWidth: img.naturalWidth
                            }))"""
                        )
                        if isinstance(raw_images, list):
                            for entry in raw_images:
                                if isinstance(entry, dict):
                                    page_image_infos.append(
                                        {str(k): v for k, v in entry.items()}
                                    )
                    try:
                        page_height = int(
                            page.evaluate(
                                "document.documentElement.scrollHeight"
                            )
                        )
                    except Exception:
                        page_height = 0
                    if page_height > _MAX_HEIGHT_PX:
                        page.screenshot(
                            path=str(screenshot_path),
                            clip={
                                "x": 0,
                                "y": 0,
                                "width": _VIEWPORT_WIDTH,
                                "height": _MAX_HEIGHT_PX,
                            },
                        )
                    else:
                        page.screenshot(path=str(screenshot_path), full_page=True)
            finally:
                browser.close()
    except WebCaptureError:
        raise
    except PlaywrightError as exc:
        raise WebCaptureError(f"falha ao capturar {target_url}: {exc}") from exc

    extracted: list[Path] = []
    if extract_images:
        extracted = extract_large_images(
            page_image_infos,
            destination_dir / "images",
            min_image_width=min_image_width,
            max_images=max_images,
        )
    return WebCaptureResult(
        url=target_url,
        title=title,
        screenshot_path=screenshot_path,
        extracted_images=extracted,
    )


# Alias usado em descrições anteriores do plano.
capture_website_fullpage = capture_website


__all__ = [
    "WebCaptureError",
    "WebCaptureResult",
    "capture_website",
    "capture_website_fullpage",
    "extract_large_images",
]
