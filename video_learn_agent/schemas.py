"""Data schemas for video-learn-agent.

All lanes share these Pydantic models. This is the contract between:
- Lane A (extractors): produces TranscriptResult
- Lane B (LLM + storage): consumes TranscriptResult, produces ExperienceCard
- Lane C (web + CLI): consumes ExperienceCard, orchestrates lanes

Defined upfront as the first artifact. Changes to this file affect all lanes.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


# ── Platform ──────────────────────────────────────────────────────────────────

class Platform(str, Enum):
    """Supported video platforms. Add new platforms here (only Bilibili/YouTube for v1)."""
    BILIBILI = "bilibili"
    YOUTUBE = "youtube"
    UNKNOWN = "unknown"


# ── Transcript extraction ─────────────────────────────────────────────────────

class TranscriptSegment(BaseModel):
    """One raw subtitle segment (before post-processing). Lane A's extractors return these."""
    text: str
    start: float = 0.0  # seconds from video start
    duration: float = 0.0


class TranscriptResult(BaseModel):
    """Output of the transcript extraction pipeline (Lane A → Lane B)."""
    platform: Platform
    video_id: str
    url: str
    title: str = ""
    channel: str = ""
    duration_seconds: int = 0
    publish_date: str = ""
    transcript_text: str  # Cleaned, joined transcript text
    raw_length_chars: int = 0
    extraction_method: str = ""  # "bilibili-api" | "youtube-transcript-api" | "yt-dlp" | "whisper" | "manual-paste"
    processed_at: str = ""


# ── Experience Card ───────────────────────────────────────────────────────────

class CounterIntuitiveClaim(BaseModel):
    claim: str
    context: str = ""
    timestamp: str = ""


class KeyNumber(BaseModel):
    number: str
    meaning: str
    timestamp: str = ""


class FailureCase(BaseModel):
    who: str
    action: str
    result: str
    lesson: str = ""
    timestamp: str = ""


class Contradiction(BaseModel):
    previous_card_id: str
    previous_claim: str
    this_claim: str
    resolution: str = ""


class CardContent(BaseModel):
    """The five-field experience card content."""
    counterintuitive: list[CounterIntuitiveClaim] = Field(default_factory=list)
    key_numbers: list[KeyNumber] = Field(default_factory=list)
    failure_cases: list[FailureCase] = Field(default_factory=list)
    executable_actions: list[str] = Field(default_factory=list)
    cross_video_contradictions: list[Contradiction] = Field(default_factory=list)


class SourceInfo(BaseModel):
    platform: str
    video_id: str
    url: str
    title: str = ""
    channel: str = ""
    duration_seconds: int = 0
    publish_date: str = ""
    processed_at: str = ""


class ProcessingMeta(BaseModel):
    model: str = ""
    prompt_version: str = "v1.0"
    transcript_length_chars: int = 0
    processing_time_ms: int = 0


class ExperienceCard(BaseModel):
    """The complete experience card (design §4.5 Schema)."""
    card_id: str
    source: SourceInfo
    content: CardContent
    processing_meta: ProcessingMeta

    @staticmethod
    def build_card_id(platform: str, video_id: str, date_str: str | None = None) -> str:
        if date_str is None:
            date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return f"{platform}-{video_id}-{date_str}"


# ── Index ─────────────────────────────────────────────────────────────────────

class CardIndexEntry(BaseModel):
    """A lightweight entry in index.json. Used for listing/searching without loading full cards."""
    card_id: str
    platform: str
    title: str
    channel: str = ""
    publish_date: str = ""
    processed_at: str = ""
    executable_action_count: int = 0
    has_contradictions: bool = False


class CardIndex(BaseModel):
    """The index.json file structure."""
    version: str = "1.0"
    cards: list[CardIndexEntry] = Field(default_factory=list)
    last_updated: str = ""


# ── Cache ─────────────────────────────────────────────────────────────────────

class CacheEntry(BaseModel):
    """A single cache entry."""
    url_hash: str
    card_id: str
    created_at: str
    expires_at: str


def url_hash(url: str) -> str:
    """Deterministic hash for a URL. Used as cache key."""
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]