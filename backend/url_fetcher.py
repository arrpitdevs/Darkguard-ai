"""Safe async HTTP fetcher for live webpage scanning with SSRF protection."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx

from backend.config import settings

MAX_REDIRECTS = 4


class UnsafeUrlError(ValueError):
    """Raised when a target URL violates safety or SSRF rules."""


class FetchFailedError(RuntimeError):
    """Raised when fetching a remote webpage fails."""


def _is_disallowed_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_public_url(url: str) -> str:
    """Validate URL scheme and ensure the host does not resolve to private/internal IPs."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise UnsafeUrlError("Only http:// and https:// URLs are allowed.")
    hostname = parsed.hostname
    if not hostname:
        raise UnsafeUrlError("URL is missing a valid hostname.")

    lowered = hostname.lower()
    if lowered in ("localhost", "127.0.0.1", "::1") or lowered.endswith((".local", ".internal")):
        raise UnsafeUrlError("Scanning local or internal addresses is blocked for security.")

    # Direct IP literal check
    try:
        ipaddress.ip_address(lowered)
        if _is_disallowed_ip(lowered):
            raise UnsafeUrlError("Target IP address belongs to a restricted or private network.")
    except ValueError:
        pass

    # DNS resolution check
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        infos = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise FetchFailedError(f"Could not resolve hostname '{hostname}'.") from exc

    if not infos:
        raise FetchFailedError(f"No IP addresses found for '{hostname}'.")

    for info in infos:
        resolved_ip = info[4][0]
        if _is_disallowed_ip(resolved_ip):
            raise UnsafeUrlError(
                f"Blocked request because '{hostname}' resolves to a restricted network address."
            )

    return url


async def fetch_webpage_html(url: str) -> tuple[str, str]:
    """Fetch HTML content from a validated public URL with redirect & size guards."""
    current_url = validate_public_url(url)
    headers = {
        "User-Agent": "DarkGuardAI/1.0 (+https://github.com/darkguard-ai)",
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.1",
        "Accept-Language": "en-US,en;q=0.8",
    }

    async with httpx.AsyncClient(
        timeout=settings.fetch_timeout,
        follow_redirects=False,
        headers=headers,
    ) as client:
        for _ in range(MAX_REDIRECTS + 1):
            try:
                response = await client.get(current_url)
            except httpx.HTTPError as exc:
                raise FetchFailedError(f"Network error fetching '{current_url}': {exc}") from exc

            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("location")
                if not location:
                    raise FetchFailedError("Redirect response lacked a Location header.")
                current_url = validate_public_url(urljoin(current_url, location))
                continue

            if response.status_code >= 400:
                raise FetchFailedError(
                    f"Target website returned HTTP {response.status_code}."
                )

            content_type = response.headers.get("content-type", "").lower()
            if content_type and not any(
                allowed in content_type for allowed in ("text/html", "application/xhtml", "text/plain")
            ):
                raise FetchFailedError(
                    f"Unsupported content type '{content_type}'. Expected HTML or plain text."
                )

            body = response.content
            if len(body) > settings.max_html_bytes:
                body = body[: settings.max_html_bytes]

            encoding = response.encoding or "utf-8"
            return body.decode(encoding, errors="replace"), current_url

    raise FetchFailedError("Too many redirects while fetching target URL.")
