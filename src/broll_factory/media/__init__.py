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

__all__ = [
    "EncoderUnavailableError",
    "FfmpegNotFoundError",
    "MediaInfo",
    "MediaProcessingError",
    "compute_sha256",
    "encode_png_stream",
    "extract_middle_frame",
    "image_to_ken_burns",
    "normalize_video",
    "probe_media",
    "require_binary",
    "resolve_h264_encoder",
]
