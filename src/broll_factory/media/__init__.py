"""Mídia: wrapper FFmpeg determinístico e utilitários."""

from broll_factory.media.ffmpeg import (
    EncoderUnavailableError,
    FfmpegNotFoundError,
    MediaInfo,
    MediaProcessingError,
    compute_sha256,
    encode_png_stream,
    extract_middle_frame,
    image_to_ken_burns,
    normalize_video,
    probe_media,
    require_binary,
    resolve_h264_encoder,
)
from broll_factory.media.quality import (
    FrameQuality,
    compute_dhash,
    evaluate_frame_quality,
    hamming_distance,
    is_visual_duplicate,
)

__all__ = [
    "EncoderUnavailableError",
    "FfmpegNotFoundError",
    "FrameQuality",
    "MediaInfo",
    "MediaProcessingError",
    "compute_dhash",
    "compute_sha256",
    "encode_png_stream",
    "evaluate_frame_quality",
    "extract_middle_frame",
    "hamming_distance",
    "image_to_ken_burns",
    "is_visual_duplicate",
    "normalize_video",
    "probe_media",
    "require_binary",
    "resolve_h264_encoder",
]
