"""Pydantic request and response schemas for DarkGuard AI."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

SeverityLevel = Literal["low", "medium", "high", "critical"]
RiskGrade = Literal["A", "B", "C", "D", "F"]
SourceType = Literal["text", "html", "url"]
LlmProvider = Literal["none", "auto", "gemini", "openai"]


class Finding(BaseModel):
    """Single detected dark pattern occurrence."""

    id: str
    category_id: str
    category_name: str
    severity: SeverityLevel
    confidence: float = Field(ge=0.0, le=1.0)
    matched_text: str
    context: str
    start: int | None = None
    end: int | None = None
    source: Literal["text", "dom", "llm"] = "text"
    explanation: str
    ethical_rewrite: str
    regulations: list[str] = Field(default_factory=list)


class CategoryBreakdown(BaseModel):
    """Aggregated risk stats for a single category."""

    category_id: str
    category_name: str
    count: int
    severity: SeverityLevel
    score_contribution: int


class LlmSummary(BaseModel):
    """Optional LLM enrichment payload."""

    used: bool = False
    provider: str | None = None
    model: str | None = None
    executive_summary: str | None = None
    overall_rewrite: str | None = None
    additional_notes: list[str] = Field(default_factory=list)
    error: str | None = None


class AnalyzeRequest(BaseModel):
    """Payload to analyze raw UX copy or HTML markup."""

    content: str = Field(min_length=1, max_length=250_000)
    source_type: Literal["text", "html"] = "text"
    title: str | None = Field(default=None, max_length=160)
    use_llm: bool = False
    llm_provider: LlmProvider = "auto"
    api_key: str | None = Field(default=None, max_length=256)
    save_history: bool = True

    @field_validator("content")
    @classmethod
    def strip_check(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Content cannot be blank or whitespace only.")
        return value


class UrlAnalyzeRequest(BaseModel):
    """Payload to fetch and analyze a live public webpage URL."""

    url: str = Field(min_length=4, max_length=2048)
    use_llm: bool = False
    llm_provider: LlmProvider = "auto"
    api_key: str | None = Field(default=None, max_length=256)
    save_history: bool = True

    @field_validator("url")
    @classmethod
    def normalize_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned.startswith(("http://", "https://")):
            cleaned = f"https://{cleaned}"
        return cleaned


class AnalysisResult(BaseModel):
    """Complete dark pattern audit result."""

    scan_id: str
    title: str
    source_type: SourceType
    target: str | None = None
    created_at: str
    risk_score: int = Field(ge=0, le=100)
    risk_grade: RiskGrade
    risk_label: str
    total_findings: int
    severity_counts: dict[str, int]
    category_breakdown: list[CategoryBreakdown]
    findings: list[Finding]
    word_count: int
    analyzed_chars: int
    dom_checks_run: int = 0
    engine_mode: str = "heuristic"
    llm_summary: LlmSummary = Field(default_factory=LlmSummary)
    snippet_preview: str = ""
    raw_excerpt: str = ""


class HistoryItem(BaseModel):
    """Compact record stored in SQLite scan history."""

    scan_id: str
    title: str
    source_type: SourceType
    target: str | None = None
    created_at: str
    risk_score: int
    risk_grade: RiskGrade
    risk_label: str
    total_findings: int
    engine_mode: str


class StatsResponse(BaseModel):
    """Aggregate dashboard metrics across saved scans."""

    total_scans: int
    average_risk_score: float
    total_findings: int
    high_risk_scans: int
    grade_distribution: dict[str, int]
    top_categories: list[dict[str, object]]
