"""Áudio/SFX: probe, normalização EBU R128 e waveform PNG via FFmpeg."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import cast

from pydantic import BaseModel

from broll_factory.media.ffmpeg import (
    MediaProcessingError,
    _remove_partial,
    _run_ffmpeg,
    _stderr_tail,
    require_binary,
)

SUPPORTED_AUDIO_EXTENSIONS = (".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac")

_TRIM_FILTERS = (
    "silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,"
    "areverse,silenceremove=start_periods=1:start_silence=0.05:"
    "start_threshold=-45dB,areverse"
)


class AudioInfo(BaseModel):
    """Metadados de áudio obtidos via ffprobe/medição loudnorm."""

    duration_sec: float
    sample_rate: int
    channels: int
    lufs: float | None = None
    peak_db: float | None = None


def _probe_duration(data: dict[str, object], stream: dict[str, object]) -> float:
    for candidate in (stream.get("duration"), _format_duration(data)):
        if isinstance(candidate, str):
            try:
                return float(candidate)
            except ValueError:
                continue
        if isinstance(candidate, (int, float)):
            return float(candidate)
    return 0.0


def _format_duration(data: dict[str, object]) -> object:
    format_obj = data.get("format")
    if isinstance(format_obj, dict):
        return cast("dict[str, object]", format_obj).get("duration")
    return None


def probe_audio(input_path: Path) -> AudioInfo:
    """Obtém duração/taxa/canais do primeiro stream de áudio via ffprobe."""
    source = Path(input_path)
    if not source.exists():
        raise FileNotFoundError(f"arquivo de áudio não encontrado: {source}")
    ffprobe = require_binary("ffprobe")
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=sample_rate,channels,duration:format=duration",
            "-of",
            "json",
            str(source),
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
            f"ffprobe falhou para {source}: {_stderr_tail(result.stderr)}"
        )
    try:
        parsed: object = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise MediaProcessingError(
            f"ffprobe retornou JSON inválido para {source}: {exc}"
        ) from exc
    if not isinstance(parsed, dict):
        raise MediaProcessingError(f"ffprobe retornou formato inesperado: {source}")
    data = cast("dict[str, object]", parsed)
    streams_obj = data.get("streams")
    if not isinstance(streams_obj, list) or not streams_obj:
        raise MediaProcessingError(f"nenhum stream de áudio em {source}")
    first = streams_obj[0]
    if not isinstance(first, dict):
        raise MediaProcessingError(f"stream de áudio inválido em {source}")
    stream = cast("dict[str, object]", first)
    duration = _probe_duration(data, stream)
    if duration <= 0:
        raise MediaProcessingError(f"áudio sem duração válida em {source}")
    sample_rate_obj = stream.get("sample_rate")
    channels_obj = stream.get("channels")
    parsed_sample_rate = 0
    if isinstance(sample_rate_obj, int):
        parsed_sample_rate = int(sample_rate_obj)
    elif isinstance(sample_rate_obj, str) and sample_rate_obj.strip().isdigit():
        parsed_sample_rate = int(sample_rate_obj.strip())
    return AudioInfo(
        duration_sec=float(duration),
        sample_rate=parsed_sample_rate,
        channels=int(channels_obj) if isinstance(channels_obj, int) else 0,
    )


def _measure_loudness(path: Path) -> tuple[float | None, float | None]:
    ffmpeg = require_binary("ffmpeg")
    try:
        result = subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-i",
                str(path),
                "-vn",
                "-af",
                "loudnorm=print_format=json",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None, None
    stderr = result.stderr
    start = stderr.rfind("{")
    end = stderr.rfind("}")
    if start < 0 or end <= start:
        return None, None
    try:
        parsed: object = json.loads(stderr[start : end + 1])
    except json.JSONDecodeError:
        return None, None
    if not isinstance(parsed, dict):
        return None, None
    data = cast("dict[str, object]", parsed)

    def as_float(value: object) -> float | None:
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                return None
        return None

    return as_float(data.get("input_i")), as_float(data.get("input_tp"))


def _normalize_pass(
    source: Path,
    destination: Path,
    *,
    target_lufs: float,
    true_peak_db: float,
    sample_rate: int,
    max_duration_sec: float,
    use_trim: bool,
) -> None:
    ffmpeg = require_binary("ffmpeg")
    filters: list[str] = []
    if use_trim:
        filters.append(_TRIM_FILTERS)
    filters.append(
        f"loudnorm=I={float(target_lufs):g}:TP={float(true_peak_db):g}:LRA=11"
    )
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-i",
        str(source),
        "-t",
        f"{float(max_duration_sec):g}",
        "-af",
        ",".join(filters),
        "-ac",
        "2",
        "-ar",
        str(int(sample_rate)),
        "-c:a",
        "pcm_s16le",
        str(destination),
    ]
    _run_ffmpeg(cmd, cleanup=destination)


def normalize_sfx(
    input_path: Path,
    output_path: Path,
    target_lufs: float = -16.0,
    true_peak_db: float = -1.5,
    sample_rate: int = 48000,
    trim_silence: bool = True,
    max_duration_sec: float = 15.0,
) -> AudioInfo:
    """Normaliza áudio para WAV estéreo com trim de silêncio e loudnorm."""
    source = Path(input_path)
    destination = Path(output_path)
    if not source.exists():
        raise FileNotFoundError(f"áudio de entrada não encontrado: {source}")
    if not (-36.0 <= float(target_lufs) <= -6.0):
        raise ValueError("target_lufs deve estar entre -36.0 e -6.0")
    if not (-6.0 <= float(true_peak_db) <= 0.0):
        raise ValueError("true_peak_db deve estar entre -6.0 e 0.0")
    if int(sample_rate) <= 0:
        raise ValueError("sample_rate deve ser > 0")
    if float(max_duration_sec) <= 0:
        raise ValueError("max_duration_sec deve ser > 0")
    destination.parent.mkdir(parents=True, exist_ok=True)

    def normalize_with(use_trim: bool) -> AudioInfo:
        _normalize_pass(
            source,
            destination,
            target_lufs=float(target_lufs),
            true_peak_db=float(true_peak_db),
            sample_rate=int(sample_rate),
            max_duration_sec=float(max_duration_sec),
            use_trim=use_trim,
        )
        return probe_audio(destination)

    info: AudioInfo | None = None
    try:
        info = normalize_with(bool(trim_silence))
    except (MediaProcessingError, FileNotFoundError):
        info = None
    if info is None or info.duration_sec < 0.05:
        if not trim_silence:
            _remove_partial(destination)
            raise MediaProcessingError(
                f"normalização de áudio falhou ou produziu duração inválida: {source}"
            )
        try:
            info = normalize_with(False)
        except (MediaProcessingError, FileNotFoundError) as exc:
            _remove_partial(destination)
            raise MediaProcessingError(
                f"normalização de áudio falhou para {source}: {exc}"
            ) from exc
        if info.duration_sec < 0.05:
            _remove_partial(destination)
            raise MediaProcessingError(
                f"áudio normalizado com duração menor que 0.05s: {source}"
            )
    lufs, peak = _measure_loudness(destination)
    return AudioInfo(
        duration_sec=float(info.duration_sec),
        sample_rate=int(info.sample_rate),
        channels=int(info.channels),
        lufs=lufs,
        peak_db=peak,
    )


def generate_waveform_png(
    audio_path: Path,
    output_png: Path,
    width: int = 640,
    height: int = 160,
) -> Path:
    """Gera PNG de waveform via ``showwavespic`` do FFmpeg."""
    source = Path(audio_path)
    destination = Path(output_png)
    if not source.exists():
        raise FileNotFoundError(f"arquivo de áudio não encontrado: {source}")
    if int(width) <= 0 or int(height) <= 0:
        raise ValueError("width e height devem ser > 0")
    ffmpeg = require_binary("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-i",
        str(source),
        "-filter_complex",
        f"showwavespic=s={int(width)}x{int(height)}:colors=0x38bdf8",
        "-frames:v",
        "1",
        str(destination),
    ]
    _run_ffmpeg(cmd, cleanup=destination)
    return destination


__all__ = [
    "SUPPORTED_AUDIO_EXTENSIONS",
    "AudioInfo",
    "generate_waveform_png",
    "normalize_sfx",
    "probe_audio",
]
