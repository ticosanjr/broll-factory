"""Matcher de roteiro/SRT: plano determinístico de B-rolls + lacunas."""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from broll_factory.search.embedder import SearchHit, SemanticSearchEngine

_TIMESTAMP_RE = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s+-->\s+(\d+):(\d{2}):(\d{2})[,.](\d{1,3})"
)
_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")


class ScriptCue(BaseModel):
    """Uma fala/cena do roteiro com seu intervalo e tags desejadas."""

    index: int
    start_sec: float
    end_sec: float
    text: str
    required_tags: list[str] = Field(default_factory=list)
    prefer_tags: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_cue(self) -> ScriptCue:
        if not (0.0 <= float(self.start_sec) < float(self.end_sec)):
            raise ValueError("ScriptCue exige 0.0 <= start_sec < end_sec")
        if not self.text.strip():
            raise ValueError("ScriptCue exige texto não vazio")
        return self


class MatchedSlot(BaseModel):
    """Cue casado com um asset aprovado do banco local."""

    cue_index: int
    start_sec: float
    end_sec: float
    query: str
    asset_id: int
    file_path: str
    duration_sec: float
    has_alpha: bool
    tags: list[str]
    score: float
    base_similarity: float


class GapSlot(BaseModel):
    """Cue sem match local acima do limiar (fallback é do orquestrador externo)."""

    cue_index: int
    start_sec: float
    end_sec: float
    query: str
    reason: Literal["no_match_above_threshold", "no_candidates"]
    best_similarity: float | None = None


class MatchPlan(BaseModel):
    """Plano completo de casamento roteiro→B-rolls."""

    total_cues: int
    matched_count: int
    gap_count: int
    coverage_ratio: float
    matched: list[MatchedSlot] = Field(default_factory=list)
    gaps: list[GapSlot] = Field(default_factory=list)


def _timestamp_to_sec(hours: str, minutes: str, seconds: str, millis: str) -> float:
    return (
        int(hours) * 3600.0
        + int(minutes) * 60.0
        + int(seconds)
        + int(millis.ljust(3, "0")) / 1000.0
    )


def _clean_cue_text(raw_text: str) -> str:
    without_tags = _TAG_RE.sub("", raw_text)
    return _WHITESPACE_RE.sub(" ", without_tags).strip()


def parse_srt(content: str) -> list[ScriptCue]:
    """Parseia conteúdo SRT (BOM/CRLF, `,` ou `.` nos ms) em cues."""
    if not isinstance(content, str):
        raise ValueError("conteúdo SRT deve ser str")
    text = content.lstrip("\ufeff")
    if not text.strip():
        raise ValueError("conteúdo SRT vazio: nenhum bloco válido encontrado")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n\s*\n", normalized)
    cues: list[ScriptCue] = []
    for block in blocks:
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        if not lines:
            continue
        cue_index: int | None = None
        timing_line: str | None = None
        cue_text_lines: list[str] = []
        if lines[0].isdigit():
            cue_index = int(lines[0])
            if len(lines) >= 2:
                timing_line = lines[1]
                cue_text_lines = lines[2:]
        else:
            timing_line = lines[0]
            cue_text_lines = lines[1:]
        if timing_line is None:
            continue
        match = _TIMESTAMP_RE.search(timing_line)
        if match is None:
            continue
        start_sec = _timestamp_to_sec(*match.group(1, 2, 3, 4))
        end_sec = _timestamp_to_sec(*match.group(5, 6, 7, 8))
        clean_text = _clean_cue_text(" ".join(cue_text_lines))
        if not clean_text:
            continue
        index = cue_index if cue_index is not None else len(cues) + 1
        try:
            cues.append(
                ScriptCue(
                    index=index,
                    start_sec=float(start_sec),
                    end_sec=float(end_sec),
                    text=clean_text,
                )
            )
        except ValueError:
            continue
    if not cues:
        raise ValueError("nenhum bloco SRT válido encontrado")
    return cues


def build_cues_from_srt(content_or_path: str | Path) -> list[ScriptCue]:
    """Monta cues a partir de conteúdo SRT ou de um caminho `.srt` existente."""
    if isinstance(content_or_path, Path):
        content = content_or_path.read_text(encoding="utf-8-sig")
        return parse_srt(content)
    text = str(content_or_path)
    if "\n" not in text and "-->" not in text:
        candidate = Path(text)
        if candidate.exists():
            return parse_srt(candidate.read_text(encoding="utf-8-sig"))
    return parse_srt(text)


def _merged_tag_lists(first: list[str], second: list[str]) -> list[str]:
    return list(dict.fromkeys([*first, *second]))


def group_cues_into_windows(
    cues: Sequence[ScriptCue],
    min_window_sec: float = 2.0,
    max_window_sec: float = 8.0,
) -> list[ScriptCue]:
    """Agrupa cues curtos consecutivos em janelas de ``min..max`` segundos."""
    if float(min_window_sec) <= 0:
        raise ValueError("min_window_sec deve ser > 0")
    if float(min_window_sec) > float(max_window_sec):
        raise ValueError("min_window_sec deve ser <= max_window_sec")
    windows: list[ScriptCue] = []
    current: ScriptCue | None = None
    for cue in cues:
        if current is None:
            current = cue.model_copy(deep=True)
        else:
            merged_duration = float(cue.end_sec) - float(current.start_sec)
            if merged_duration <= float(max_window_sec):
                current = current.model_copy(
                    update={
                        "end_sec": float(cue.end_sec),
                        "text": f"{current.text} {cue.text}",
                        "required_tags": _merged_tag_lists(
                            current.required_tags, cue.required_tags
                        ),
                        "prefer_tags": _merged_tag_lists(
                            current.prefer_tags, cue.prefer_tags
                        ),
                    },
                    deep=True,
                )
            else:
                windows.append(current)
                current = cue.model_copy(deep=True)
        if current is not None and (
            float(current.end_sec) - float(current.start_sec) >= float(min_window_sec)
        ):
            windows.append(current)
            current = None
    if current is not None:
        windows.append(current)
    return windows


def _slot_from_hit(cue: ScriptCue, hit: SearchHit) -> MatchedSlot:
    asset = hit.asset
    file_path = str(asset.file_path) if asset is not None else ""
    duration = float(asset.duration_sec) if asset is not None else 0.0
    has_alpha = bool(asset.has_alpha) if asset is not None else False
    tags = list(asset.tags) if asset is not None else []
    return MatchedSlot(
        cue_index=int(cue.index),
        start_sec=float(cue.start_sec),
        end_sec=float(cue.end_sec),
        query=cue.text,
        asset_id=int(hit.asset_id),
        file_path=file_path,
        duration_sec=duration,
        has_alpha=has_alpha,
        tags=tags,
        score=float(hit.score),
        base_similarity=float(hit.base_similarity),
    )


def match_cues(
    cues: Sequence[ScriptCue],
    search_engine: SemanticSearchEngine,
    min_score: float = 0.22,
    allow_intra_video_reuse: bool = False,
    now: datetime | None = None,
) -> MatchPlan:
    """Casa cues em sequência sem repetir asset no mesmo vídeo (anti-repetição)."""
    cue_list = list(cues)
    if not cue_list:
        return MatchPlan(
            total_cues=0,
            matched_count=0,
            gap_count=0,
            coverage_ratio=0.0,
            matched=[],
            gaps=[],
        )
    ref_now = now or datetime.now(UTC)
    used_in_video: dict[int, datetime] = {}
    used_ids: set[int] = set()
    matched: list[MatchedSlot] = []
    gaps: list[GapSlot] = []

    for cue in cue_list:
        hits = search_engine.search(
            cue.text,
            tags=list(cue.required_tags) or None,
            prefer_tags=list(cue.prefer_tags) or None,
            min_score=float(min_score),
            limit=max(10, len(used_ids) + 5),
            virtual_used_at=dict(used_in_video),
            now=ref_now,
        )
        chosen: SearchHit | None = None
        if allow_intra_video_reuse:
            chosen = hits[0] if hits else None
        else:
            for hit in hits:
                if int(hit.asset_id) not in used_ids:
                    chosen = hit
                    break
        if chosen is None:
            best_similarity = float(hits[0].base_similarity) if hits else None
            gaps.append(
                GapSlot(
                    cue_index=int(cue.index),
                    start_sec=float(cue.start_sec),
                    end_sec=float(cue.end_sec),
                    query=cue.text,
                    reason="no_match_above_threshold",
                    best_similarity=best_similarity,
                )
            )
            continue
        asset_id = int(chosen.asset_id)
        slot = _slot_from_hit(cue, chosen)
        if not slot.file_path:
            repo = getattr(search_engine, "repo", None)
            get_asset = getattr(repo, "get_asset", None)
            if callable(get_asset):
                asset = get_asset(asset_id)
                if asset is not None:
                    slot.file_path = str(asset.file_path)
                    slot.duration_sec = float(asset.duration_sec)
                    slot.has_alpha = bool(asset.has_alpha)
                    slot.tags = list(asset.tags)
        matched.append(slot)
        used_in_video[asset_id] = ref_now
        used_ids.add(asset_id)

    total = len(cue_list)
    return MatchPlan(
        total_cues=total,
        matched_count=len(matched),
        gap_count=len(gaps),
        coverage_ratio=(len(matched) / total) if total else 0.0,
        matched=matched,
        gaps=gaps,
    )


__all__ = [
    "GapSlot",
    "MatchPlan",
    "MatchedSlot",
    "ScriptCue",
    "build_cues_from_srt",
    "group_cues_into_windows",
    "match_cues",
    "parse_srt",
]
