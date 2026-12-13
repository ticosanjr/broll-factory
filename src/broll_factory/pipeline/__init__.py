"""Pipeline de ingestão unificado por URL e matcher de roteiro/SRT."""

from broll_factory.pipeline.export import export_match_plan_fcpxml
from broll_factory.pipeline.ingest import (
    BatchIngestReport,
    IngestPipeline,
    classify_url,
)
from broll_factory.pipeline.jobs import JobManager, JobRecord, JobStatus
from broll_factory.pipeline.maintenance import DhashBackfillReport, backfill_dhashes
from broll_factory.pipeline.matcher import (
    GapSlot,
    MatchedSlot,
    MatchPlan,
    MusicTrackPlan,
    ScriptCue,
    SfxSuggestion,
    attach_music_tracks,
    attach_sfx_suggestions,
    build_cues_from_srt,
    group_cues_into_windows,
    match_cues,
    parse_srt,
)
from broll_factory.pipeline.music import MusicIngestPipeline, infer_music_tags_from_name
from broll_factory.pipeline.sfx import SfxIngestPipeline, infer_sfx_tags_from_name

__all__ = [
    "BatchIngestReport",
    "DhashBackfillReport",
    "GapSlot",
    "IngestPipeline",
    "JobManager",
    "JobRecord",
    "JobStatus",
    "MatchPlan",
    "MatchedSlot",
    "MusicIngestPipeline",
    "MusicTrackPlan",
    "ScriptCue",
    "SfxIngestPipeline",
    "SfxSuggestion",
    "attach_music_tracks",
    "attach_sfx_suggestions",
    "backfill_dhashes",
    "build_cues_from_srt",
    "classify_url",
    "export_match_plan_fcpxml",
    "group_cues_into_windows",
    "infer_music_tags_from_name",
    "infer_sfx_tags_from_name",
    "match_cues",
    "parse_srt",
]
