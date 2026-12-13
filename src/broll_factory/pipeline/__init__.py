"""Pipeline de ingestão unificado por URL e matcher de roteiro/SRT."""

from broll_factory.pipeline.ingest import (
    BatchIngestReport,
    IngestPipeline,
    classify_url,
)
from broll_factory.pipeline.matcher import (
    GapSlot,
    MatchedSlot,
    MatchPlan,
    ScriptCue,
    build_cues_from_srt,
    group_cues_into_windows,
    match_cues,
    parse_srt,
)

__all__ = [
    "BatchIngestReport",
    "GapSlot",
    "IngestPipeline",
    "MatchPlan",
    "MatchedSlot",
    "ScriptCue",
    "build_cues_from_srt",
    "classify_url",
    "group_cues_into_windows",
    "match_cues",
    "parse_srt",
]
