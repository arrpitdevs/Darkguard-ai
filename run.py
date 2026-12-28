"""One-command launcher for DarkGuard AI."""

from __future__ import annotations

import os
import threading
import webbrowser

import uvicorn

from backend.config import settings


def _open_browser(url: str) -> None:
    try:
        webbrowser.open(url)
    except Exception:
        pass


def main() -> None:
    host = settings.host
    port = settings.port
    display_host = "127.0.0.1" if host in ("0.0.0.0", "::") else host
    url = f"http://{display_host}:{port}"

    print("=" * 60)
    print("  DarkGuard AI — Dark Pattern Detector")
    print(f"  Web UI   : {url}")
    print(f"  API Docs : {url}/docs")
    print(f"  Health   : {url}/api/health")
    print("=" * 60)

    if os.getenv("DARKGUARD_NO_BROWSER", "").lower() not in ("1", "true", "yes"):
        timer = threading.Timer(1.2, _open_browser, args=(url,))
        timer.daemon = True
        timer.start()

    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        reload=settings.env == "development",
        log_level=settings.log_level,
    )


if __name__ == "__main__":
    main()
