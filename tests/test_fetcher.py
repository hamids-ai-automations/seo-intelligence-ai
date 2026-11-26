"""URL validation and SSRF guard tests for the crawler boundary.

The fetcher is the only module that talks to arbitrary user-supplied hosts, so
its refusals matter more than its successes. Nothing here touches the network:
every rejected URL must be refused *before* a request is attempted.
"""

from __future__ import annotations

import pytest

from modules import fetcher
from modules.fetcher import UnsafeURLError, sitemap_declared


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("example.com", "https://example.com/"),
        ("  example.com/pricing  ", "https://example.com/pricing"),
        ("HTTP://Example.COM/Path", "http://example.com/Path"),
        ("https://example.com", "https://example.com/"),
        ("https://example.com/a?b=1#fragment", "https://example.com/a?b=1"),
    ],
)
def test_normalize_url_defaults_scheme_and_strips_fragment(raw: str, expected: str) -> None:
    assert fetcher.normalize_url(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "ftp://example.com/file.txt",
        "file:///C:/Windows/win.ini",
        "gopher://example.com/1",
        "https://",
    ],
)
def test_normalize_url_rejects_unsupported_or_incomplete_input(raw: str) -> None:
    with pytest.raises(UnsafeURLError):
        fetcher.normalize_url(raw)


@pytest.mark.parametrize("raw", ["javascript:alert(1)", "data:text/html,<h1>hi</h1>", "vbscript:msgbox"])
def test_scheme_lookalikes_never_reach_the_network(
    raw: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A scheme-less ``javascript:`` string must fail validation, not be fetched."""

    def _explode(*_args: object, **_kwargs: object) -> None:
        raise AssertionError(f"network call attempted for {raw}")

    def _no_such_host(*_args: object, **_kwargs: object) -> None:
        raise fetcher.socket.gaierror("name or service not known")

    monkeypatch.setattr(fetcher.requests, "get", _explode)
    monkeypatch.setattr(fetcher.socket, "getaddrinfo", _no_such_host)

    result = fetcher.fetch(raw)

    assert result.ok is False
    assert result.status_code == 0
    assert "could not be resolved" in result.error


@pytest.mark.parametrize(
    "address",
    [
        "http://127.0.0.1/",
        "http://127.0.0.1:8501/",
        "http://10.0.0.5/admin",
        "http://192.168.1.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/",
    ],
)
def test_private_and_loopback_hosts_are_refused_before_any_request(
    address: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _explode(*_args: object, **_kwargs: object) -> None:
        raise AssertionError(f"network call attempted for {address}")

    monkeypatch.setattr(fetcher.requests, "get", _explode)

    result = fetcher.fetch(address)

    assert result.ok is False
    assert result.status_code == 0
    assert "private or reserved" in result.error
    assert result.text == ""
    assert result.html_bytes == 0


def test_unsupported_scheme_returns_a_result_instead_of_raising() -> None:
    result = fetcher.fetch("ftp://example.com/data.csv")
    assert result.ok is False
    assert "Only http and https" in result.error
    assert result.final_url == "ftp://example.com/data.csv"


def test_fetch_robots_and_sitemap_apply_their_own_byte_budgets(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[str, int]] = []

    def _fake_fetch(url: str, *, timeout: int = 0, max_bytes: int = 0, extra_path: str = "") -> object:
        seen.append((extra_path, max_bytes))
        return fetcher.FetchResult(url=url, final_url=url, ok=True, status_code=200)

    monkeypatch.setattr(fetcher, "fetch", _fake_fetch)

    fetcher.fetch_robots("https://example.com/blog")
    fetcher.fetch_sitemap("https://example.com/blog")

    assert seen == [("/robots.txt", 128 * 1024), ("/sitemap.xml", 512 * 1024)]


def test_origin_of_reduces_a_url_to_scheme_and_host() -> None:
    assert fetcher.origin_of("https://example.com/blog/post?utm=1") == "https://example.com"


@pytest.mark.parametrize(
    ("robots_text", "expected"),
    [
        ("User-agent: *\nDisallow:\nSitemap: https://example.com/sitemap.xml", True),
        ("  sitemap: https://example.com/sitemap_index.xml", True),
        ("User-agent: *\nDisallow: /admin", False),
        ("", False),
    ],
)
def test_sitemap_declared_reads_robots_txt(robots_text: str, expected: bool) -> None:
    assert sitemap_declared(robots_text) is expected
