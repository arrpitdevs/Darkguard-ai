"""SQLite repository for DarkGuard AI scan history and analytics."""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

from backend.schemas import AnalysisResult, HistoryItem, StatsResponse


class ScanDatabase:
    """Lightweight, thread-safe SQLite store for completed scans."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scans (
                    scan_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    target TEXT,
                    created_at TEXT NOT NULL,
                    risk_score INTEGER NOT NULL,
                    risk_grade TEXT NOT NULL,
                    risk_label TEXT NOT NULL,
                    total_findings INTEGER NOT NULL,
                    engine_mode TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_scans_created_at ON scans(created_at DESC)"
            )
            conn.commit()

    def save_scan(self, result: AnalysisResult) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO scans (
                    scan_id, title, source_type, target, created_at,
                    risk_score, risk_grade, risk_label, total_findings,
                    engine_mode, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.scan_id,
                    result.title,
                    result.source_type,
                    result.target,
                    result.created_at,
                    result.risk_score,
                    result.risk_grade,
                    result.risk_label,
                    result.total_findings,
                    result.engine_mode,
                    result.model_dump_json(),
                ),
            )
            conn.commit()

    def list_scans(self, limit: int = 40) -> list[HistoryItem]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT scan_id, title, source_type, target, created_at,
                       risk_score, risk_grade, risk_label, total_findings, engine_mode
                FROM scans
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (max(1, min(limit, 200)),),
            ).fetchall()
        return [HistoryItem(**dict(row)) for row in rows]

    def get_scan(self, scan_id: str) -> AnalysisResult | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM scans WHERE scan_id = ?",
                (scan_id,),
            ).fetchone()
        if not row:
            return None
        return AnalysisResult.model_validate_json(row["payload_json"])

    def delete_scan(self, scan_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM scans WHERE scan_id = ?", (scan_id,))
            conn.commit()
            return cur.rowcount > 0

    def clear_all(self) -> int:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM scans")
            conn.commit()
            return cur.rowcount

    def get_stats(self) -> StatsResponse:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT risk_score, risk_grade, total_findings, payload_json FROM scans"
            ).fetchall()

        if not rows:
            return StatsResponse(
                total_scans=0,
                average_risk_score=0.0,
                total_findings=0,
                high_risk_scans=0,
                grade_distribution={"A": 0, "B": 0, "C": 0, "D": 0, "F": 0},
                top_categories=[],
            )

        grade_dist = {"A": 0, "B": 0, "C": 0, "D": 0, "F": 0}
        cat_counts: dict[str, dict[str, object]] = {}
        score_sum = 0
        findings_sum = 0
        high_risk = 0

        for row in rows:
            score = int(row["risk_score"])
            grade = str(row["risk_grade"])
            score_sum += score
            findings_sum += int(row["total_findings"])
            if score >= 61:
                high_risk += 1
            if grade in grade_dist:
                grade_dist[grade] += 1

            try:
                payload = json.loads(row["payload_json"])
                for item in payload.get("category_breakdown", []):
                    cid = item["category_id"]
                    if cid not in cat_counts:
                        cat_counts[cid] = {
                            "category_id": cid,
                            "category_name": item["category_name"],
                            "count": 0,
                        }
                    cat_counts[cid]["count"] = int(cat_counts[cid]["count"]) + int(item["count"])
            except Exception:
                continue

        top_categories = sorted(
            cat_counts.values(),
            key=lambda x: int(x["count"]),
            reverse=True,
        )[:6]

        return StatsResponse(
            total_scans=len(rows),
            average_risk_score=round(score_sum / len(rows), 1),
            total_findings=findings_sum,
            high_risk_scans=high_risk,
            grade_distribution=grade_dist,
            top_categories=top_categories,
        )
