"""Wrapper determinístico de ffmpeg/ffprobe (NVENC com fallback CPU)."""

from __future__ import annotations

import contextlib
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterable
from functools import cache
from io import BufferedIOBase
from pathlib import Path
from typing import Literal, cast

from PIL import Image
from pydantic import BaseModel

VideoEncoder = Literal["auto", "h264_nvenc", "libx264"]
ResolvedEncoder = Literal["h264_nvenc", "libx264"]
AlphaFormat = Literal["webm", "mov"]
BinaryName = Literal["ffmpeg", "ffprobe"]

_ENCODER_LINE_RE = re.compile(r"^[VAS][A-Z.]{5}$")
_ALPHA_PIX_FMTS = frozenset(
    {
        "abgr",
        "argb",
        "bgra",
        "bgra64be",
        "bgra64le",
        "gbra",
        "gbrp10le",
        "rgba",
        "rgba64be",
        "rgba64le",
        "ya16be",
        "ya16le",
        "ya8",
        "yuva420p",
        "yuva422p",
        "yuva444p",
        "yuva444p10le",
        "yuva420p9le",
        "yuva420p10le",
        "yuva422p9le",
        "yuva422p10le",
        "yuva444p9le",
        "yuva444p12le",
    }
)


class FfmpegNotFoundError(RuntimeError):
    """Binário ffmpeg/ffprobe ausente no PATH."""


class EncoderUnavailableError(RuntimeError):
    """Encoder explicitamente solicitado indisponível."""


class MediaProcessingError(RuntimeError):
    """Falha ao processar mídia com ffmpeg/ffprobe."""


class MediaInfo(BaseModel):
    """Metadados de mídia obtidos via ffprobe."""

    duration_sec: float
    width: int
    height: int
    fps: float
    has_audio: bool
    has_alpha: bool


def require_binary(name: BinaryName) -> str:
    """Localiza um binário no PATH ou falha de forma explícita."""
    resolved = shutil.which(name)
    if resolved is None:
        raise FfmpegNotFoundError(
            f"binário obrigatório não encontrado no PATH: {name}. "
            f"Instale o FFmpeg (https://ffmpeg.org/download.html) e garanta "
            f"que '{name}' esteja no PATH."
        )
    return resolved


def stderr_tail(text: str, limit: int = 4000) -> str:
    cleaned = text.strip()
    return cleaned[-limit:] if len(cleaned) > limit else cleaned


def remove_partial(path: Path) -> None:
    with contextlib.suppress(OSError):
        path.unlink(missing_ok=True)


def run_ffmpeg(cmd: list[str], *, cleanup: Path | None = None) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=600,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        if cleanup is not None:
            remove_partial(cleanup)
        raise MediaProcessingError(f"falha ao executar {cmd[0]}: {exc}") from exc
    if result.returncode != 0:
        if cleanup is not None:
            remove_partial(cleanup)
        raise MediaProcessingError(
            f"{cmd[0]} falhou (exit {result.returncode}): "
            f"{stderr_tail(result.stderr)}"
        )
    return result


@cache
def list_ffmpeg_encoders() -> frozenset[str]:
    ffmpeg = require_binary("ffmpeg")
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-encoders"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=60,
    )
    if result.returncode != 0:
        raise MediaProcessingError(
            f"ffmpeg -encoders falhou: {stderr_tail(result.stderr)}"
        )
    encoders: set[str] = set()
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and _ENCODER_LINE_RE.match(parts[0]):
            encoders.add(parts[1])
    return frozenset(encoders)


@cache
def _nvenc_encode_works() -> bool:
    ffmpeg = require_binary("ffmpeg")
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=black:s=64x64:d=0.04",
        "-c:v",
        "h264_nvenc",
        "-f",
        "null",
        "-",
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def resolve_h264_encoder(
    preference: VideoEncoder,
) -> ResolvedEncoder:
    """Resolve o encoder H.264, testando NVENC real no modo ``auto``."""
    if preference == "libx264":
        return "libx264"
    if preference not in ("auto", "h264_nvenc"):
        raise ValueError(f"preferência de encoder inválida: {preference!r}")
    listed = "h264_nvenc" in list_ffmpeg_encoders()
    works = listed and _nvenc_encode_works()
    if preference == "h264_nvenc":
        if not works:
            raise EncoderUnavailableError(
                "encoder h264_nvenc solicitado, mas indisponível ou sem "
                "GPU/driver compatível (teste real de encode falhou)"
            )
        return "h264_nvenc"
    return "h264_nvenc" if works else "libx264"


def _h264_encode_args(resolved: ResolvedEncoder) -> list[str]:
    if resolved == "h264_nvenc":
        return [
            "-c:v",
            "h264_nvenc",
            "-rc",
            "vbr",
            "-cq",
            "19",
            "-b:v",
            "0",
            "-preset",
            "p4",
        ]
    return ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast"]


def _parse_frame_rate(value: object) -> float:
    if not isinstance(value, str) or not value:
        return 0.0
    numerator_text, slash, denominator_text = value.partition("/")
    try:
        numerator = float(numerator_text)
        denominator = float(denominator_text) if slash else 1.0
    except ValueError:
        return 0.0
    if denominator == 0:
        return 0.0
    return numerator / denominator


def _has_alpha_pix_fmt(pix_fmt: str) -> bool:
    fmt = pix_fmt.strip().lower()
    return fmt in _ALPHA_PIX_FMTS or fmt.startswith(("yuva", "rgba", "argb", "abgr"))


def probe_media(path: Path) -> MediaInfo:
    """Obtém duração, dimensões, fps, áudio e canal alfa via ffprobe."""
    media_path = Path(path)
    if not media_path.exists():
        raise FileNotFoundError(f"arquivo de mídia não encontrado: {media_path}")
    ffprobe = require_binary("ffprobe")
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=120,
    )
    if result.returncode != 0:
        raise MediaProcessingError(
            f"ffprobe falhou para {media_path}: {stderr_tail(result.stderr)}"
        )
    try:
        parsed: object = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise MediaProcessingError(
            f"ffprobe retornou JSON inválido para {media_path}: {exc}"
        ) from exc
    if not isinstance(parsed, dict):
        raise MediaProcessingError(f"ffprobe retornou formato inesperado: {media_path}")
    data = cast("dict[str, object]", parsed)
    streams_obj = data.get("streams")
    if not isinstance(streams_obj, list):
        raise MediaProcessingError(f"ffprobe sem streams para {media_path}")
    video: dict[str, object] | None = None
    has_audio = False
    for stream_obj in streams_obj:
        if not isinstance(stream_obj, dict):
            continue
        stream = cast("dict[str, object]", stream_obj)
        codec_type = stream.get("codec_type")
        if codec_type == "video" and video is None:
            video = stream
        elif codec_type == "audio":
            has_audio = True
    if video is None:
        raise MediaProcessingError(f"nenhum stream de vídeo em {media_path}")

    width_obj = video.get("width")
    height_obj = video.get("height")
    width = int(width_obj) if isinstance(width_obj, (int, float)) else 0
    height = int(height_obj) if isinstance(height_obj, (int, float)) else 0
    if width <= 0 or height <= 0:
        raise MediaProcessingError(
            f"stream de vídeo sem dimensões válidas em {media_path}"
        )

    duration = 0.0
    format_obj = data.get("format")
    if isinstance(format_obj, dict):
        fmt = cast("dict[str, object]", format_obj)
        fmt_duration = fmt.get("duration")
        if isinstance(fmt_duration, str):
            try:
                duration = float(fmt_duration)
            except ValueError:
                duration = 0.0
    if duration <= 0:
        stream_duration = video.get("duration")
        if isinstance(stream_duration, str):
            try:
                duration = float(stream_duration)
            except ValueError:
                duration = 0.0

    fps = _parse_frame_rate(video.get("avg_frame_rate"))
    if fps <= 0:
        fps = _parse_frame_rate(video.get("r_frame_rate"))
    pix_fmt = video.get("pix_fmt")
    has_alpha = _has_alpha_pix_fmt(pix_fmt) if isinstance(pix_fmt, str) else False
    if not has_alpha:
        # WebM/VP9 sinaliza alpha via tag alpha_mode=1 (pix_fmt vem como yuv420p)
        tags_obj = video.get("tags")
        if isinstance(tags_obj, dict):
            tags = cast("dict[str, object]", tags_obj)
            if str(tags.get("alpha_mode", "")) == "1":
                has_alpha = True
    return MediaInfo(
        duration_sec=float(duration),
        width=width,
        height=height,
        fps=float(fps),
        has_audio=has_audio,
        has_alpha=has_alpha,
    )


def compute_sha256(path: Path) -> str:
    """SHA-256 do arquivo em chunks de 65536 bytes."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_video(
    input_path: Path,
    output_path: Path,
    encoder: VideoEncoder = "auto",
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
) -> MediaInfo:
    """Normaliza para ``width``x``height``/``fps`` sem áudio (pad preto)."""
    source = Path(input_path)
    destination = Path(output_path)
    if not source.exists():
        raise FileNotFoundError(f"vídeo de entrada não encontrado: {source}")
    if width <= 0 or height <= 0 or fps <= 0:
        raise ValueError("width, height e fps devem ser > 0")
    ffmpeg = require_binary("ffmpeg")
    resolved = resolve_h264_encoder(encoder)
    destination.parent.mkdir(parents=True, exist_ok=True)
    video_filter = (
        f"fps={fps},"
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black"
    )
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-i",
        str(source),
        "-an",
        "-vf",
        video_filter,
        *_h264_encode_args(resolved),
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(destination),
    ]
    run_ffmpeg(cmd, cleanup=destination)
    return probe_media(destination)


def extract_middle_frame(
    video_path: Path, output_png: Path, duration_sec: float | None = None
) -> Path:
    """Extrai 1 frame PNG em ``duration/2`` (fallback 0.0 se < 0.2s)."""
    source = Path(video_path)
    destination = Path(output_png)
    if not source.exists():
        raise FileNotFoundError(f"vídeo não encontrado: {source}")
    if duration_sec is not None and float(duration_sec) < 0:
        raise ValueError("duration_sec não pode ser negativo")
    if duration_sec is not None and float(duration_sec) > 0:
        effective_duration = float(duration_sec)
    else:
        effective_duration = float(probe_media(source).duration_sec)
    seek_sec = effective_duration / 2 if effective_duration >= 0.2 else 0.0
    ffmpeg = require_binary("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-ss",
        f"{seek_sec:.6f}",
        "-i",
        str(source),
        "-frames:v",
        "1",
        str(destination),
    ]
    run_ffmpeg(cmd, cleanup=destination)
    return destination


def _image_size(path: Path) -> tuple[int, int]:
    try:
        with Image.open(path) as image:
            image.load()
            return int(image.size[0]), int(image.size[1])
    except Exception as exc:
        raise ValueError(f"imagem inválida ou ilegível: {path}: {exc}") from exc


def image_to_ken_burns(
    image_path: Path,
    output_path: Path,
    duration_sec: float = 5.0,
    fps: int = 30,
    zoom_end: float = 1.12,
    min_width: int = 800,
    encoder: VideoEncoder = "auto",
) -> MediaInfo:
    """Converte imagem estática em clipe Ken Burns 1920x1080 sem áudio."""
    source = Path(image_path)
    destination = Path(output_path)
    if not source.exists():
        raise FileNotFoundError(f"imagem não encontrada: {source}")
    if duration_sec <= 0 or fps <= 0:
        raise ValueError("duration_sec e fps devem ser > 0")
    if zoom_end < 1.0:
        raise ValueError("zoom_end deve ser >= 1.0")
    image_width, image_height = _image_size(source)
    if image_width < min_width:
        raise ValueError(
            f"imagem com largura {image_width}px abaixo do mínimo "
            f"de {min_width}px: {source}"
        )
    if image_height <= 0:
        raise ValueError(f"imagem com altura inválida: {source}")
    ffmpeg = require_binary("ffmpeg")
    resolved = resolve_h264_encoder(encoder)
    destination.parent.mkdir(parents=True, exist_ok=True)
    total_frames = max(1, round(duration_sec * fps))
    increment = (zoom_end - 1.0) / max(1, total_frames - 1) if zoom_end > 1.0 else 0.0
    zoom_expr = f"min(1+{increment:.10f}*on,{zoom_end:.10f})"
    video_filter = (
        "scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,"
        f"zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":d=1:s=1920x1080:fps={fps}"
    )
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-loop",
        "1",
        "-framerate",
        str(fps),
        "-i",
        str(source),
        "-vf",
        video_filter,
        "-t",
        f"{duration_sec:.6f}",
        "-an",
        *_h264_encode_args(resolved),
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(destination),
    ]
    run_ffmpeg(cmd, cleanup=destination)
    return probe_media(destination)


def _close_and_wait(proc: subprocess.Popen[bytes]) -> None:
    if proc.stdin is not None:
        with contextlib.suppress(BrokenPipeError, OSError):
            proc.stdin.close()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=15)


def _read_stderr_tail(handle: BufferedIOBase) -> str:
    try:
        handle.seek(0)
        content = handle.read()
    except OSError:
        return ""
    return stderr_tail(content.decode("utf-8", errors="replace"))


def encode_png_stream(
    frames: Iterable[bytes],
    output_path: Path,
    fps: int = 30,
    alpha: bool = False,
    alpha_format: AlphaFormat = "webm",
    encoder: VideoEncoder = "auto",
) -> MediaInfo:
    """Codifica frames PNG (iterável) via stdin para MP4/WebM/MOV."""
    destination = Path(output_path)
    if fps <= 0:
        raise ValueError("fps deve ser > 0")
    if alpha_format not in ("webm", "mov"):
        raise ValueError(f"alpha_format inválido: {alpha_format!r}")
    ffmpeg = require_binary("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "png",
        "-framerate",
        str(fps),
        "-i",
        "-",
    ]
    if not alpha:
        cmd += [
            "-an",
            *_h264_encode_args(resolve_h264_encoder(encoder)),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
        ]
    elif alpha_format == "webm":
        cmd += [
            "-an",
            "-c:v",
            "libvpx-vp9",
            "-pix_fmt",
            "yuva420p",
            "-auto-alt-ref",
            "0",
            "-b:v",
            "0",
            "-crf",
            "30",
        ]
    else:
        cmd += [
            "-an",
            "-c:v",
            "prores_ks",
            "-profile:v",
            "4444",
            "-pix_fmt",
            "yuva444p10le",
        ]
    cmd.append(str(destination))

    with tempfile.TemporaryFile() as stderr_file:
        proc: subprocess.Popen[bytes] | None = None
        frame_count = 0
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=stderr_file,
            )
            assert proc.stdin is not None
            try:
                for frame in frames:
                    if not frame:
                        raise ValueError("frame PNG vazio não é permitido")
                    frame_count += 1
                    proc.stdin.write(bytes(frame))
            except ValueError:
                _close_and_wait(proc)
                remove_partial(destination)
                raise
            except (BrokenPipeError, OSError) as exc:
                _close_and_wait(proc)
                remove_partial(destination)
                raise MediaProcessingError(
                    f"falha ao enviar frames para ffmpeg: "
                    f"{_read_stderr_tail(stderr_file)}"
                ) from exc
            except BaseException:
                _close_and_wait(proc)
                remove_partial(destination)
                raise
            _close_and_wait(proc)
            if frame_count == 0:
                remove_partial(destination)
                raise ValueError("encode_png_stream recebeu 0 frames")
            if proc.returncode != 0:
                detail = _read_stderr_tail(stderr_file)
                remove_partial(destination)
                raise MediaProcessingError(
                    f"ffmpeg falhou (exit {proc.returncode}): {detail}"
                )
        except (OSError, subprocess.TimeoutExpired) as exc:
            if proc is not None:
                _close_and_wait(proc)
            remove_partial(destination)
            raise MediaProcessingError(
                f"falha ao executar ffmpeg: {exc}"
            ) from exc
    return probe_media(destination)


__all__ = [
    "AlphaFormat",
    "BinaryName",
    "EncoderUnavailableError",
    "FfmpegNotFoundError",
    "MediaInfo",
    "MediaProcessingError",
    "ResolvedEncoder",
    "VideoEncoder",
    "compute_sha256",
    "encode_png_stream",
    "extract_middle_frame",
    "image_to_ken_burns",
    "list_ffmpeg_encoders",
    "normalize_video",
    "probe_media",
    "remove_partial",
    "require_binary",
    "resolve_h264_encoder",
    "run_ffmpeg",
    "stderr_tail",
]
