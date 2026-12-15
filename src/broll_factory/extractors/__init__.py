"""Extratores custo zero: Tweets, sites/imagens e vídeo (yt-dlp/PySceneDetect)."""

from broll_factory.extractors.tweet import (
    ManualTweetProvider,
    ProviderNotConfiguredError,
    SyndicationTweetProvider,
    TweetData,
    TweetExtractionError,
    TweetProvider,
    TwitterApiIoProvider,
    download_image_as_data_uri,
    extract_tweet_id,
    resolve_tweet_provider,
)
from broll_factory.extractors.video import (
    DiscoveredVideo,
    VideoExtractionError,
    build_ytdlp_auth_args,
    download_audio_section,
    download_video_section,
    search_youtube_urls,
    slice_video_into_brolls,
)
from broll_factory.extractors.web import (
    WebCaptureError,
    WebCaptureResult,
    capture_website,
    capture_website_fullpage,
    extract_large_images,
)

__all__ = [
    "DiscoveredVideo",
    "ManualTweetProvider",
    "ProviderNotConfiguredError",
    "SyndicationTweetProvider",
    "TweetData",
    "TweetExtractionError",
    "TweetProvider",
    "TwitterApiIoProvider",
    "VideoExtractionError",
    "WebCaptureError",
    "WebCaptureResult",
    "build_ytdlp_auth_args",
    "capture_website",
    "capture_website_fullpage",
    "download_audio_section",
    "download_image_as_data_uri",
    "download_video_section",
    "extract_large_images",
    "extract_tweet_id",
    "resolve_tweet_provider",
    "search_youtube_urls",
    "slice_video_into_brolls",
]
