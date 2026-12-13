"""Download (yt-dlp) e fatiamento (PySceneDetect + FFmpeg) de vídeos."""

from __future__ import annotations

import contextlib
import math
import subprocess
import sys
from pathlib import Path
from typing import cast

from broll_factory.media.ffmpeg import (
    MediaProcessingError,
    VideoEncoder,
    normalize_video,
    probe_media,
    require_binary,
)

EncoderArg = VideoEncoder


class VideoExtractionError(RuntimeError):
    """Falha ao baixar/fatiar vídeo com yt-dlp/PySceneDetect."""


def _stderr_tail(text: str, limit: int = 4000) -> str:
    cleaned = text.strip()
    return cleaned[-limit:] if len(cleaned) > limit else cleaned


def download_video_section(
    url: str,
    output_dir: Path,
    start_sec: float | None = None,
    end_sec: float | None = None,
    max_height: int = 1080,
) -> Path:
    """Baixa (trecho de) um vídeo com ``sys.executable -m yt_dlp``."""
    target_url = str(url).strip()
    if not target_url:
        raise ValueError("url não pode ser vazia")
    if max_height <= 0:
        raise ValueError("max_height deve ser > 0")
    if (start_sec is None) != (end_sec is None):
        raise ValueError(
            "start_sec e end_sec devem ser informados juntos para recorte"
        )
    if (
        start_sec is not None
        and end_sec is not None
        and (start_sec < 0 or not start_sec < end_sec)
    ):
        raise ValueError(
            f"intervalo inválido: start_sec={start_sec} end_sec={end_sec} "
            "(esperado 0 <= start_sec < end_sec)"
        )
    destination_dir = Path(output_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    format_arg = (
        f"bv*[height<={max_height}]+ba/b[height<={max_height}]/best"
    )
    cmd: list[str] = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--no-playlist",
        "-f",
        format_arg,
        "--merge-output-format",
        "mp4",
        "-o",
        str(destination_dir / "%(title).200B [%(id)s].%(ext)s"),
        "--print",
        "after_move:filepath",
    ]
    if start_sec is not None and end_sec is not None:
        cmd += [
            "--download-sections",
            f"*{start_sec}-{end_sec}",
            "--force-keyframes-at-cuts",
        ]
    cmd.append(target_url)
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        raise VideoExtractionError(f"falha ao executar yt-dlp: {exc}") from exc
    if result.returncode != 0:
        raise VideoExtractionError(
            f"yt-dlp falhou (exit {result.returncode}): "
            f"{_stderr_tail(result.stderr)}"
        )
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not lines:
        raise VideoExtractionError(
            "yt-dlp concluiu sem retornar o caminho do arquivo baixado"
        )
    return Path(lines[-1])


def _timecode_seconds(value: object) -> float:
    seconds_attr = getattr(value, "seconds", None)
    if isinstance(seconds_attr, (int, float)):
        return float(seconds_attr)
    getter = getattr(value, "get_seconds", None)
    if callable(getter):
        result = getter()
        if isinstance(result, (int, float)):
            return float(result)
    raise VideoExtractionError(f"Timecode sem conversão para segundos: {value!r}")


def _detect_scene_intervals(input_video: Path) -> list[tuple[float, float]]:
    try:
        from scenedetect import ContentDetector, SceneManager, open_video
    except ImportError as exc:
        raise VideoExtractionError(
            "PySceneDetect não instalado; instale com "
            "'pip install \"scenedetect[opencv]\"'"
        ) from exc
    try:
        video = open_video(str(input_video))
        try:
            manager = SceneManager()
            manager.add_detector(ContentDetector(threshold=27.0))
            manager.detect_scenes(video, show_progress=False)
            scene_list = manager.get_scene_list()
        finally:
            release = getattr(video, "release", None)
            if callable(release):
                release()
    except VideoExtractionError:
        raise
    except Exception as exc:
        raise VideoExtractionError(
            f"falha na detecção de cenas em {input_video}: {exc}"
        ) from exc
    intervals: list[tuple[float, float]] = []
    for item in scene_list:
        pair = cast("tuple[object, object]", item)
        start = _timecode_seconds(pair[0])
        end = _timecode_seconds(pair[1])
        if end > start:
            intervals.append((float(start), float(end)))
    return intervals


def _fixed_windows(duration_sec: float, window_sec: float) -> list[tuple[float, float]]:
    windows: list[tuple[float, float]] = []
    start = 0.0
    while start < duration_sec:
        end = min(start + window_sec, duration_sec)
        windows.append((start, end))
        start = end
    return windows


def _build_intervals(
    duration_sec: float,
    scenes: list[tuple[float, float]],
    min_sec: float,
    max_sec: float,
    max_clips: int,
) -> list[tuple[float, float]]:
    raw = scenes if scenes else _fixed_windows(duration_sec, max_sec)
    intervals: list[tuple[float, float]] = []
    for start, end in raw:
        if len(intervals) >= max_clips:
            break
        length = end - start
        if length < min_sec:
            continue
        if length <= max_sec:
            intervals.append((float(start), float(end)))
            continue
        parts = int(math.ceil(length / max_sec))
        part_len = length / parts
        for index in range(parts):
            if len(intervals) >= max_clips:
                break
            seg_start = start + index * part_len
            seg_end = end if index == parts - 1 else start + (index + 1) * part_len
            intervals.append((float(seg_start), float(seg_end)))
    return intervals[:max_clips]


def _cut_segment(
    input_video: Path, segment_path: Path, start_sec: float, duration_sec: float
) -> None:
    ffmpeg = require_binary("ffmpeg")
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-ss",
        f"{start_sec:.3f}",
        "-i",
        str(input_video),
        "-t",
        f"{duration_sec:.3f}",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        str(segment_path),
    ]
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
        raise MediaProcessingError(f"falha ao recortar segmento: {exc}") from exc
    if result.returncode != 0:
        raise MediaProcessingError(
            f"ffmpeg falhou ao recortar segmento "
            f"(exit {result.returncode}): {_stderr_tail(result.stderr)}"
        )


def slice_video_into_brolls(
    input_video: Path,
    output_dir: Path,
    min_sec: float = 4.0,
    max_sec: float = 8.0,
    max_clips: int = 40,
    encoder: EncoderArg = "auto",
) -> list[Path]:
    """Fatia um vídeo em B-rolls normalizados 1920x1080/30 sem áudio."""
    source = Path(input_video)
    destination_dir = Path(output_dir)
    if not source.exists():
        raise FileNotFoundError(f"vídeo de entrada não encontrado: {source}")
    if min_sec <= 0:
        raise ValueError("min_sec deve ser > 0")
    if max_sec < min_sec:
        raise ValueError("max_sec deve ser >= min_sec")
    if max_clips <= 0:
        raise ValueError("max_clips deve ser > 0")
    destination_dir.mkdir(parents=True, exist_ok=True)
    info = probe_media(source)
    scenes = _detect_scene_intervals(source)
    intervals = _build_intervals(
        info.duration_sec, scenes, float(min_sec), float(max_sec), int(max_clips)
    )
    results: list[Path] = []
    for index, (start_sec, end_sec) in enumerate(intervals, start=1):
        duration = end_sec - start_sec
        if duration <= 0:
            continue
        segment_path = destination_dir / f".segment_{index:03d}.tmp.mp4"
        output_path = destination_dir / f"clip_{index:03d}.mp4"
        try:
            _cut_segment(source, segment_path, float(start_sec), float(duration))
            normalize_video(segment_path, output_path, encoder=encoder)
        finally:
            with contextlib.suppress(OSError):
                segment_path.unlink(missing_ok=True)
        results.append(output_path)
    return results


__all__ = [
    "VideoExtractionError",
    "download_video_section",
    "slice_video_into_brolls",
]
