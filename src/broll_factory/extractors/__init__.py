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
    VideoExtractionError,
    download_video_section,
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
    "capture_website",
    "capture_website_fullpage",
    "download_image_as_data_uri",
    "download_video_section",
    "extract_large_images",
    "extract_tweet_id",
    "resolve_tweet_provider",
    "slice_video_into_brolls",
]
