"""Network boundary for the crawler.

Every outbound request in the app goes through this module, which enforces the
guard rails that matter for a tool that fetches arbitrary user-supplied URLs:

* only http/https schemes are accepted,
* hostnames that resolve to loopback / private / link-local / reserved addresses
  are refused (basic SSRF protection),
* responses are capped by byte count, not only by timeout,
* failures return a result object instead of raising, so pages can fall back to
  the bundled sample data without a try/except of their own.
"""

from __future__ import annotations

import ipaddress
import socket
import time
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse, urlunparse

import requests

from modules.config import (
    ALLOWED_SCHEMES,
    FETCH_TIMEOUT_SECONDS,
    FETCH_USER_AGENT,
    MAX_FETCH_BYTES,
)


@dataclass(frozen=True, slots=True)
class FetchResult:
    url: str
    final_url: str
    ok: bool
    status_code: int
    text: str = ""
    html_bytes: int = 0
    error: str = ""
    elapsed_ms: int = 0

    @property
    def reason(self) -> str:
        if self.ok:
            return f"HTTP {self.status_code}"
        return self.error or f"HTTP {self.status_code}"


class UnsafeURLError(ValueError):
    """Raised when a URL fails validation before any request is made."""


def normalize_url(raw: str) -> str:
    """Trim, default the scheme to https and validate the result."""
    candidate = (raw or "").strip()
    if not candidate:
        raise UnsafeURLError("Enter a URL to audit.")
    if "://" not in candidate:
        candidate = f"https://{candidate}"
    parsed = urlparse(candidate)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise UnsafeURLError(f"Only http and https URLs are supported, received '{parsed.scheme}'.")
    if not parsed.hostname:
        raise UnsafeURLError("That URL has no hostname.")
    normalized = urlunparse(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path or "/",
            parsed.params,
            parsed.query,
            "",
        )
    )
    return normalized


def _assert_public_host(hostname: str) -> None:
    """Refuse hosts that resolve into non-public address space."""
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise UnsafeURLError(f"Host '{hostname}' could not be resolved: {exc}") from exc

    for info in infos:
        address = info[4][0]
        try:
            ip = ipaddress.ip_address(address)
        except ValueError as exc:  # pragma: no cover - defensive
            raise UnsafeURLError(f"Unresolvable address '{address}'.") from exc
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            raise UnsafeURLError("Refusing to fetch a host that resolves to a private or reserved address.")


def fetch(
    url: str,
    *,
    timeout: int = FETCH_TIMEOUT_SECONDS,
    max_bytes: int = MAX_FETCH_BYTES,
    extra_path: str = "",
) -> FetchResult:
    """Fetch one document with the guard rails described in the module docstring."""
    try:
        target = normalize_url(urljoin(url, extra_path) if extra_path else url)
        _assert_public_host(urlparse(target).hostname or "")
    except UnsafeURLError as exc:
        return FetchResult(url=url, final_url=url, ok=False, status_code=0, error=str(exc))

    started = time.perf_counter()
    try:
        with requests.get(
            target,
            headers={"User-Agent": FETCH_USER_AGENT, "Accept": "text/html,application/xhtml+xml"},
            timeout=timeout,
            stream=True,
            allow_redirects=True,
        ) as response:
            chunks: list[bytes] = []
            size = 0
            for chunk in response.iter_content(chunk_size=64 * 1024):
                chunks.append(chunk)
                size += len(chunk)
                if size >= max_bytes:
                    break
            body = b"".join(chunks)[:max_bytes]
            encoding = response.encoding or "utf-8"
            try:
                text = body.decode(encoding, errors="replace")
            except LookupError:
                text = body.decode("utf-8", errors="replace")
            elapsed = int((time.perf_counter() - started) * 1000)
            return FetchResult(
                url=target,
                final_url=response.url,
                ok=response.ok,
                status_code=response.status_code,
                text=text,
                html_bytes=len(body),
                error="" if response.ok else f"HTTP {response.status_code} {response.reason}",
                elapsed_ms=elapsed,
            )
    except requests.RequestException as exc:
        elapsed = int((time.perf_counter() - started) * 1000)
        return FetchResult(
            url=target,
            final_url=target,
            ok=False,
            status_code=0,
            error=f"{type(exc).__name__}: {exc}",
            elapsed_ms=elapsed,
        )


def origin_of(url: str) -> str:
    """Return scheme://host for a URL (used for /robots.txt and /sitemap.xml)."""
    parsed = urlparse(normalize_url(url))
    return f"{parsed.scheme}://{parsed.netloc}"


def fetch_robots(url: str) -> FetchResult:
    return fetch(url, extra_path="/robots.txt", max_bytes=128 * 1024)


def fetch_sitemap(url: str) -> FetchResult:
    return fetch(url, extra_path="/sitemap.xml", max_bytes=512 * 1024)


def sitemap_declared(robots_text: str) -> bool:
    return any(line.strip().lower().startswith("sitemap:") for line in robots_text.splitlines())
