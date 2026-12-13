"""Áudio/SFX: probe, normalização EBU R128 e waveform PNG via FFmpeg."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import cast

import numpy as np
from pydantic import BaseModel

from broll_factory.media.ffmpeg import (
    MediaProcessingError,
    remove_partial,
    require_binary,
    run_ffmpeg,
    stderr_tail,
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
            f"ffprobe falhou para {source}: {stderr_tail(result.stderr)}"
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


def _parse_loudnorm_metrics(stderr: str) -> tuple[float | None, float | None]:
    """Extrai output_i/output_tp (finitos) do bloco JSON do loudnorm."""
    start_brace = stderr.rfind("{")
    end_brace = stderr.rfind("}")
    if start_brace < 0 or end_brace <= start_brace:
        return None, None
    try:
        parsed: object = json.loads(stderr[start_brace : end_brace + 1])
    except json.JSONDecodeError:
        return None, None
    if not isinstance(parsed, dict):
        return None, None
    data = cast("dict[str, object]", parsed)

    def as_finite_float(value: object) -> float | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            number = float(value)
        elif isinstance(value, str):
            try:
                number = float(value.strip())
            except ValueError:
                return None
        else:
            return None
        return number if math.isfinite(number) else None

    return as_finite_float(data.get("output_i")), as_finite_float(data.get("output_tp"))


def _normalize_pass(
    source: Path,
    destination: Path,
    *,
    target_lufs: float,
    true_peak_db: float,
    sample_rate: int,
    max_duration_sec: float,
    use_trim: bool,
) -> tuple[float | None, float | None]:
    ffmpeg = require_binary("ffmpeg")
    filters: list[str] = []
    if use_trim:
        filters.append(_TRIM_FILTERS)
    filters.append(
        f"loudnorm=I={float(target_lufs):g}:TP={float(true_peak_db):g}"
        ":LRA=11:print_format=json"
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
    result = run_ffmpeg(cmd, cleanup=destination)
    return _parse_loudnorm_metrics(result.stderr)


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

    def normalize_with(
        use_trim: bool,
    ) -> tuple[AudioInfo, tuple[float | None, float | None]]:
        metrics = _normalize_pass(
            source,
            destination,
            target_lufs=float(target_lufs),
            true_peak_db=float(true_peak_db),
            sample_rate=int(sample_rate),
            max_duration_sec=float(max_duration_sec),
            use_trim=use_trim,
        )
        return probe_audio(destination), metrics

    info: AudioInfo | None = None
    metrics: tuple[float | None, float | None] = (None, None)
    try:
        info, metrics = normalize_with(bool(trim_silence))
    except (MediaProcessingError, FileNotFoundError):
        info = None
    if info is None or info.duration_sec < 0.05:
        if not trim_silence:
            remove_partial(destination)
            raise MediaProcessingError(
                f"normalização de áudio falhou ou produziu duração inválida: {source}"
            )
        try:
            info, metrics = normalize_with(False)
        except (MediaProcessingError, FileNotFoundError) as exc:
            remove_partial(destination)
            raise MediaProcessingError(
                f"normalização de áudio falhou para {source}: {exc}"
            ) from exc
        if info.duration_sec < 0.05:
            remove_partial(destination)
            raise MediaProcessingError(
                f"áudio normalizado com duração menor que 0.05s: {source}"
            )
    lufs, peak = metrics
    return AudioInfo(
        duration_sec=float(info.duration_sec),
        sample_rate=int(info.sample_rate),
        channels=int(info.channels),
        lufs=lufs,
        peak_db=peak,
    )


def normalize_music(
    input_path: Path,
    output_path: Path,
    target_lufs: float = -24.0,
    true_peak_db: float = -2.0,
    sample_rate: int = 48000,
    max_duration_sec: float = 600.0,
) -> AudioInfo:
    """Normaliza música para FLAC estéreo 48kHz em passada única de loudnorm."""
    source = Path(input_path)
    destination = Path(output_path)
    if not source.exists():
        raise FileNotFoundError(f"áudio de entrada não encontrado: {source}")
    if not (-36.0 <= float(target_lufs) <= -12.0):
        raise ValueError("target_lufs de música deve estar entre -36.0 e -12.0")
    if not (-6.0 <= float(true_peak_db) <= 0.0):
        raise ValueError("true_peak_db de música deve estar entre -6.0 e 0.0")
    if int(sample_rate) <= 0:
        raise ValueError("sample_rate deve ser > 0")
    if float(max_duration_sec) <= 0:
        raise ValueError("max_duration_sec deve ser > 0")
    ffmpeg = require_binary("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    loudnorm = (
        f"loudnorm=I={float(target_lufs):g}:TP={float(true_peak_db):g}"
        ":LRA=11:print_format=json"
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
        loudnorm,
        "-ac",
        "2",
        "-ar",
        str(int(sample_rate)),
        "-c:a",
        "flac",
        str(destination),
    ]
    result = run_ffmpeg(cmd, cleanup=destination)
    lufs, peak = _parse_loudnorm_metrics(result.stderr)
    info = probe_audio(destination)
    return AudioInfo(
        duration_sec=float(info.duration_sec),
        sample_rate=int(info.sample_rate),
        channels=int(info.channels),
        lufs=lufs,
        peak_db=peak,
    )


def estimate_bpm(
    audio_path: Path, min_bpm: float = 60.0, max_bpm: float = 180.0
) -> float | None:
    """Estima BPM por autocorrelação do envelope de energia (janelas de 20ms)."""
    source = Path(audio_path)
    if not source.exists():
        raise FileNotFoundError(f"arquivo de áudio não encontrado: {source}")
    if float(min_bpm) <= 0 or float(max_bpm) <= 0 or float(min_bpm) > float(max_bpm):
        raise ValueError("intervalo de BPM inválido: esperado 0 < min_bpm <= max_bpm")
    ffmpeg = require_binary("ffmpeg")
    sample_rate = 8000
    try:
        proc = subprocess.Popen(
            [
                ffmpeg,
                "-v",
                "error",
                "-i",
                str(source),
                "-t",
                "45",
                "-ac",
                "1",
                "-ar",
                str(sample_rate),
                "-f",
                "f32le",
                "-",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        stdout, stderr = proc.communicate(timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise MediaProcessingError(f"falha ao decodificar áudio para BPM: {exc}") from exc
    if proc.returncode != 0:
        detail = stderr.decode("utf-8", errors="replace").strip()[-2000:]
        raise MediaProcessingError(
            f"ffmpeg falhou ao decodificar {source} para BPM: {detail}"
        )
    samples = np.frombuffer(stdout, dtype=np.float32)
    if samples.size < sample_rate * 2:
        return None
    window = 160  # 20ms a 8000Hz
    usable = (samples.size // window) * window
    if usable <= 0:
        return None
    frames = samples[:usable].reshape(-1, window)
    envelope = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
    if envelope.size < 4:
        return None
    onset = np.maximum(0.0, np.diff(envelope))
    if onset.size == 0 or float(np.max(onset)) <= 0.0:
        return None
    centered = onset - float(np.mean(onset))
    corr = np.correlate(centered, centered, mode="full")[onset.size - 1 :]
    if corr.size == 0 or float(corr[0]) <= 0.0:
        return None
    corr = corr / float(corr[0])
    envelope_fps = sample_rate / float(window)
    min_lag = max(1, int(round(envelope_fps * 60.0 / float(max_bpm))))
    max_lag = int(round(envelope_fps * 60.0 / float(min_bpm)))
    upper = min(max_lag, corr.size - 1)
    if upper < min_lag:
        return None
    segment = corr[min_lag : upper + 1]
    peak = float(np.max(segment))
    if peak < 0.15:
        return None
    # Correção de oitava: prefere o menor lag (BPM mais rápido) quase tão forte
    # quanto o pico global, evitando estimar metade do tempo real (120 -> 60).
    threshold = max(0.15, 0.9 * peak)
    best_lag = min_lag + int(np.argmax(segment >= threshold))
    return round(float(envelope_fps * 60.0 / best_lag), 1)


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
    run_ffmpeg(cmd, cleanup=destination)
    return destination


__all__ = [
    "SUPPORTED_AUDIO_EXTENSIONS",
    "AudioInfo",
    "estimate_bpm",
    "generate_waveform_png",
    "normalize_music",
    "normalize_sfx",
    "probe_audio",
]
