"""Utilidades web puras: fragmentos de texto WICG, locale, bloqueio e ``data:`` URI."""

from __future__ import annotations

import base64
import binascii
import re
from pathlib import Path
from typing import Literal
from urllib.parse import unquote, urlparse

from broll_factory.io_utils import write_bytes_atomic

DATA_URI_MIME_EXT: dict[str, str] = {
    "video/mp4": ".mp4",
    "video/webm": ".webm",
    "video/quicktime": ".mov",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}

_BLOCK_MARKERS: tuple[str, ...] = (
    "just a moment...",
    "checking your browser",
    "attention required! | cloudflare",
    "verify you are human",
    "enable javascript and cookies to continue",
    "access denied",
    "pardon our interruption",
    "sorry, you have been blocked",
    "cf-chl-widget",
    "challenges.cloudflare.com",
)

_BLOCKED_STATUS_CODES = frozenset({401, 403, 429, 503})

_LOCALE_SEGMENTS: tuple[tuple[frozenset[str], str], ...] = (
    (frozenset({"br", "pt-br", "pt"}), "pt-BR"),
    (frozenset({"es", "es-es", "es-mx"}), "es-ES"),
    (frozenset({"it", "it-it"}), "it-IT"),
    (frozenset({"fr", "fr-fr"}), "fr-FR"),
    (frozenset({"de", "de-de"}), "de-DE"),
)


def _clean_fragment_text(raw: str) -> str:
    decoded = unquote(raw, encoding="utf-8", errors="replace")
    return re.sub(r"\s+", " ", decoded).strip()


def parse_text_fragment_parts(
    url: str,
) -> tuple[str, str | None, str | None]:
    """Desmonta ``#:~:text=`` em ``(base_url, text_start, text_end)``."""
    target = str(url).strip()
    base_url, separator, fragment = target.partition("#")
    if not separator or ":~:" not in fragment:
        return (base_url, None, None)
    directive = fragment.partition(":~:")[2]
    raw_value: str | None = None
    for param in directive.split("&"):
        if param.startswith("text="):
            raw_value = param[len("text=") :]
            break
    if raw_value is None:
        return (base_url, None, None)
    segments = [segment for segment in raw_value.split(",")]
    if segments and segments[0].endswith("-"):
        segments = segments[1:]
    if len(segments) > 1 and segments[-1].startswith("-"):
        segments = segments[:-1]
    if not segments:
        return (base_url, None, None)
    text_start = _clean_fragment_text(segments[0]) or None
    text_end = _clean_fragment_text(segments[1]) if len(segments) > 1 else None
    if text_end == "":
        text_end = None
    return (base_url, text_start, text_end)


def parse_text_fragment(url: str) -> tuple[str, str | None]:
    """Retorna ``(base_url, highlight_text)`` usando o início do trecho."""
    base_url, text_start, _text_end = parse_text_fragment_parts(url)
    return (base_url, text_start)


def infer_locale_from_url(url: str, default_locale: str = "auto") -> str:
    """Infere o locale pelos segmentos do path (ou usa o default explícito)."""
    if default_locale != "auto":
        return default_locale
    path = urlparse(str(url)).path.lower()
    segments = {segment for segment in path.split("/") if segment}
    for candidates, locale in _LOCALE_SEGMENTS:
        if segments & candidates:
            return locale
    return "en-US"


def detect_block_reason(
    status_code: int | None, title: str, body_text: str
) -> str | None:
    """Detecta telas de bloqueio/Cloudflare sem falso positivo em artigos longos."""
    title_folded = str(title).casefold()
    body_folded = str(body_text).casefold()
    body_length = len(str(body_text).strip())
    title_has_marker = any(marker in title_folded for marker in _BLOCK_MARKERS)
    body_has_marker = any(marker in body_folded for marker in _BLOCK_MARKERS)
    markers_present = title_has_marker or (body_has_marker and body_length < 4000)
    if markers_present:
        return "cloudflare_or_bot_challenge"
    if status_code in _BLOCKED_STATUS_CODES and body_length < 2500:
        return f"http_{status_code}_blocked"
    return None


def decode_data_uri_to_file(
    data_uri: str,
    output_dir: Path,
    stem: str,
    *,
    max_bytes: int = 100 * 1024 * 1024,
) -> tuple[Path, Literal["video", "image"]]:
    """Decodifica ``data:<mime>;base64,...`` de vídeo/imagem para arquivo atômico."""
    text = str(data_uri).strip()
    if not text.startswith("data:"):
        raise ValueError("data URI inválida: esperado prefixo data:")
    header, comma, payload = text.partition(",")
    if not comma:
        raise ValueError("data URI inválida: sem vírgula separando header/payload")
    if not header.lower().endswith(";base64"):
        raise ValueError("data URI inválida: apenas base64 é suportado")
    mime = header[len("data:") : -len(";base64")].strip().lower()
    extension = DATA_URI_MIME_EXT.get(mime)
    if extension is None:
        raise ValueError(f"MIME de data URI não suportado: {mime or '<vazio>'}")
    if not payload.strip():
        raise ValueError("data URI inválida: payload vazio")
    estimated_size = (len(payload) * 3) // 4
    if estimated_size > int(max_bytes):
        raise ValueError(
            f"data URI excede o limite de {max_bytes} bytes (estimado {estimated_size})"
        )
    try:
        decoded = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"payload base64 inválido na data URI: {exc}") from exc
    if not decoded:
        raise ValueError("data URI inválida: payload decodificado vazio")
    if len(decoded) > int(max_bytes):
        raise ValueError(f"data URI excede o limite de {max_bytes} bytes")
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", str(stem)).strip("-") or "media"
    destination = Path(output_dir) / f"{safe_stem}{extension}"
    write_bytes_atomic(destination, decoded)
    kind: Literal["video", "image"] = "video" if mime.startswith("video/") else "image"
    return (destination, kind)


__all__ = [
    "DATA_URI_MIME_EXT",
    "decode_data_uri_to_file",
    "detect_block_reason",
    "infer_locale_from_url",
    "parse_text_fragment",
    "parse_text_fragment_parts",
]
