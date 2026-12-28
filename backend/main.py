"""FastAPI application entrypoint for DarkGuard AI."""

from __future__ import annotations

import csv
import io
import uuid

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from backend.config import settings
from backend.database import ScanDatabase
from backend.detector import detect_text_patterns, score_findings, utc_now_iso
from backend.html_parser import analyze_html
from backend.llm_enhancer import enhance_with_llm
from backend.schemas import (
    AnalysisResult,
    AnalyzeRequest,
    HistoryItem,
    LlmSummary,
    StatsResponse,
    UrlAnalyzeRequest,
)
from backend.taxonomy import list_categories
from backend.url_fetcher import FetchFailedError, UnsafeUrlError, fetch_webpage_html

app = FastAPI(
    title="DarkGuard AI API",
    description="AI-powered dark pattern detector for UX copy, HTML markup, and live webpages.",
    version=settings.version,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = ScanDatabase(settings.db_path)


def _derive_title(provided: str | None, source_type: str, target: str | None, text: str) -> str:
    if provided and provided.strip():
        return provided.strip()[:160]
    if target:
        return target[:120]
    first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    if first_line:
        return (first_line[:72] + "...") if len(first_line) > 72 else first_line
    return f"Untitled {source_type.upper()} Scan"


async def _run_pipeline(
    content: str,
    source_type: str,
    title: str | None,
    target: str | None,
    use_llm: bool,
    llm_provider: str,
    api_key: str | None,
    save_history: bool,
) -> AnalysisResult:
    dom_checks_run = 0
    dom_findings = []
    extracted_title = title

    if source_type in ("html", "url"):
        parsed = analyze_html(content)
        analysis_text = parsed.visible_text
        dom_findings = parsed.dom_findings
        dom_checks_run = parsed.checks_run
        if not extracted_title and parsed.title:
            extracted_title = parsed.title
    else:
        analysis_text = content

    text_findings = detect_text_patterns(analysis_text)
    all_findings = text_findings + dom_findings

    risk_score, risk_grade, risk_label, severity_counts, breakdown = score_findings(all_findings)

    llm_summary = LlmSummary()
    engine_mode = "heuristic"
    if use_llm:
        llm_summary = await enhance_with_llm(
            text=analysis_text,
            findings=all_findings,
            requested_provider=llm_provider,
            client_api_key=api_key,
        )
        if llm_summary.used and llm_summary.provider:
            engine_mode = f"hybrid+{llm_summary.provider}"

    result = AnalysisResult(
        scan_id=f"dg_{uuid.uuid4().hex[:12]}",
        title=_derive_title(extracted_title, source_type, target, analysis_text),
        source_type=source_type,  # type: ignore[arg-type]
        target=target,
        created_at=utc_now_iso(),
        risk_score=risk_score,
        risk_grade=risk_grade,  # type: ignore[arg-type]
        risk_label=risk_label,
        total_findings=len(all_findings),
        severity_counts=severity_counts,
        category_breakdown=breakdown,
        findings=all_findings,
        word_count=len(analysis_text.split()),
        analyzed_chars=len(analysis_text),
        dom_checks_run=dom_checks_run,
        engine_mode=engine_mode,
        llm_summary=llm_summary,
        snippet_preview=analysis_text[:400],
        raw_excerpt=analysis_text[:12000],
    )

    if save_history:
        db.save_scan(result)

    return result


def _result_to_markdown(scan: AnalysisResult) -> str:
    lines = [
        f"# DarkGuard AI Audit Report — {scan.title}",
        "",
        f"- **Scan ID:** `{scan.scan_id}`",
        f"- **Source:** `{scan.source_type}`" + (f" ({scan.target})" if scan.target else ""),
        f"- **Timestamp:** `{scan.created_at}`",
        f"- **Engine:** `{scan.engine_mode}`",
        f"- **Risk Score:** **{scan.risk_score}/100** (Grade **{scan.risk_grade}** — {scan.risk_label})",
        f"- **Total Findings:** {scan.total_findings}",
        "",
        "## Severity Summary",
        "",
        "| Critical | High | Medium | Low |",
        "| :---: | :---: | :---: | :---: |",
        f"| {scan.severity_counts.get('critical', 0)} | {scan.severity_counts.get('high', 0)} | "
        f"{scan.severity_counts.get('medium', 0)} | {scan.severity_counts.get('low', 0)} |",
        "",
    ]

    if scan.llm_summary.used and scan.llm_summary.executive_summary:
        lines.extend(
            [
                "## AI Executive Summary",
                "",
                scan.llm_summary.executive_summary,
                "",
            ]
        )

    lines.extend(["## Detailed Findings", ""])
    if not scan.findings:
        lines.append("No manipulative dark patterns were detected in this scan.")
    else:
        for idx, f in enumerate(scan.findings, 1):
            lines.extend(
                [
                    f"### {idx}. {f.category_name} (`{f.severity.upper()}` · {int(f.confidence * 100)}% confidence)",
                    f"- **Matched:** `{f.matched_text}`",
                    f"- **Why it matters:** {f.explanation}",
                    f"- **Ethical alternative:** {f.ethical_rewrite}",
                    f"- **Regulations:** {', '.join(f.regulations)}",
                    "",
                ]
            )
    return "\n".join(lines)


@app.get("/api/health")
def health_check() -> dict[str, object]:
    """Check service status and configured optional LLM providers."""
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.version,
        "llm_configured": {
            "gemini": bool(settings.gemini_api_key),
            "openai": bool(settings.openai_api_key),
        },
        "allow_client_api_keys": settings.allow_client_api_keys,
    }


@app.get("/api/taxonomy")
def get_taxonomy() -> dict[str, object]:
    """Return the full dark pattern taxonomy and regulatory references."""
    categories = list_categories()
    return {"count": len(categories), "categories": categories}


@app.post("/api/analyze", response_model=AnalysisResult)
async def analyze_content(req: AnalyzeRequest) -> AnalysisResult:
    """Analyze raw UX copy or HTML markup for dark patterns."""
    return await _run_pipeline(
        content=req.content,
        source_type=req.source_type,
        title=req.title,
        target=None,
        use_llm=req.use_llm,
        llm_provider=req.llm_provider,
        api_key=req.api_key,
        save_history=req.save_history,
    )


@app.post("/api/analyze-url", response_model=AnalysisResult)
async def analyze_url(req: UrlAnalyzeRequest) -> AnalysisResult:
    """Safely fetch a public URL and audit its HTML and visible copy."""
    try:
        html, final_url = await fetch_webpage_html(req.url)
    except UnsafeUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FetchFailedError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return await _run_pipeline(
        content=html,
        source_type="url",
        title=None,
        target=final_url,
        use_llm=req.use_llm,
        llm_provider=req.llm_provider,
        api_key=req.api_key,
        save_history=req.save_history,
    )


@app.get("/api/history", response_model=list[HistoryItem])
def get_history(limit: int = Query(default=40, ge=1, le=200)) -> list[HistoryItem]:
    """List recent scans stored in SQLite."""
    return db.list_scans(limit=limit)


@app.get("/api/history/{scan_id}", response_model=AnalysisResult)
def get_history_item(scan_id: str) -> AnalysisResult:
    """Retrieve a complete saved scan report by ID."""
    result = db.get_scan(scan_id)
    if not result:
        raise HTTPException(status_code=404, detail="Scan not found.")
    return result


@app.delete("/api/history/{scan_id}")
def delete_history_item(scan_id: str) -> dict[str, object]:
    """Delete a single scan from history."""
    deleted = db.delete_scan(scan_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Scan not found.")
    return {"deleted": True, "scan_id": scan_id}


@app.delete("/api/history")
def clear_history() -> dict[str, object]:
    """Clear all saved scans."""
    count = db.clear_all()
    return {"cleared": count}


@app.get("/api/stats", response_model=StatsResponse)
def get_stats() -> StatsResponse:
    """Return aggregate risk analytics across stored scans."""
    return db.get_stats()


@app.get("/api/export/{scan_id}")
def export_scan(
    scan_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|csv|json)$"),
):
    """Export a saved scan as Markdown, CSV, or JSON."""
    scan = db.get_scan(scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found.")

    if format == "json":
        return scan

    if format == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            ["category", "severity", "confidence", "source", "matched_text", "explanation", "ethical_rewrite"]
        )
        for f in scan.findings:
            writer.writerow(
                [f.category_name, f.severity, f.confidence, f.source, f.matched_text, f.explanation, f.ethical_rewrite]
            )
        buffer.seek(0)
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{scan_id}.csv"'},
        )

    md = _result_to_markdown(scan)
    return PlainTextResponse(
        content=md,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{scan_id}.md"'},
    )


# Mount static frontend & assets
if settings.assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(settings.assets_dir)), name="assets")

if settings.frontend_dir.exists():
    app.mount("/css", StaticFiles(directory=str(settings.frontend_dir / "css")), name="css")
    app.mount("/js", StaticFiles(directory=str(settings.frontend_dir / "js")), name="js")


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    index_path = settings.frontend_dir / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found.")
    return FileResponse(str(index_path))
