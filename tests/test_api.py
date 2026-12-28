"""API integration tests for DarkGuard AI FastAPI endpoints."""

from fastapi.testclient import TestClient

from backend.main import app, db
from backend.url_fetcher import UnsafeUrlError, validate_public_url

client = TestClient(app)


def test_health_and_taxonomy_endpoints() -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    tax = client.get("/api/taxonomy")
    assert tax.status_code == 200
    assert tax.json()["count"] >= 12


def test_analyze_history_export_and_delete_flow() -> None:
    resp = client.post(
        "/api/analyze",
        json={
            "title": "Pytest Checkout Scan",
            "source_type": "text",
            "content": "Hurry! Only 2 items left in stock! No thanks, I hate saving money.",
            "use_llm": False,
            "save_history": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    scan_id = data["scan_id"]
    assert data["risk_score"] > 0
    assert data["total_findings"] >= 2

    # Export markdown & csv
    md = client.get(f"/api/export/{scan_id}?format=markdown")
    assert md.status_code == 200
    assert "DarkGuard AI Audit Report" in md.text

    csv_resp = client.get(f"/api/export/{scan_id}?format=csv")
    assert csv_resp.status_code == 200
    assert "matched_text" in csv_resp.text

    # Stats & cleanup
    stats = client.get("/api/stats")
    assert stats.status_code == 200
    assert stats.json()["total_scans"] >= 1

    deleted = client.delete(f"/api/history/{scan_id}")
    assert deleted.status_code == 200
    assert db.get_scan(scan_id) is None


def test_ssrf_blocks_localhost_and_private_ips() -> None:
    for bad_url in ("http://127.0.0.1:8000", "http://localhost/admin", "http://169.254.169.254/latest/meta-data/"):
        try:
            validate_public_url(bad_url)
            raise AssertionError(f"Expected UnsafeUrlError for {bad_url}")
        except UnsafeUrlError:
            pass
