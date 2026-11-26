"""Shared pytest fixtures.

The suite is deliberately hermetic: no test reaches the network and no test
touches the developer's SQLite file. Everything is derived from the bundled
sample sites or from hand-built ``PageFacts`` objects.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from modules import parser, samples  # noqa: E402  (path set up above)
from modules.models import PageFacts  # noqa: E402


@pytest.fixture(scope="session")
def sample_keys() -> list[str]:
    return list(samples.SAMPLE_SITES)


@pytest.fixture(params=list(samples.SAMPLE_SITES))
def sample_facts(request: pytest.FixtureRequest) -> PageFacts:
    """Parsed facts for each bundled sample site (weak / mid / strong)."""
    site = samples.get_sample(request.param)
    return parser.parse_html(
        site["html"],
        url=site["url"],
        final_url=site["url"],
        status_code=200,
        html_bytes=len(site["html"].encode("utf-8")),
        source=f"sample:{request.param}",
    )


@pytest.fixture
def html_fixture() -> str:
    """A small but deliberately imperfect document used by the parser tests."""
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>  Reliable   SEO Audits for SaaS Teams  </title>
  <meta name="description" content="Audit crawlability, on-page and content in one pass.">
  <meta name="robots" content="noindex, follow">
  <link rel="canonical" href="/pricing">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta property="og:title" content="og title">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">{"@context":"https://schema.org"}</script>
</head>
<body>
  <header><nav><a href="/a">Read more</a><a href="/b">click here</a></nav></header>
  <main>
    <h1>SEO audits that ship</h1>
    <h3>Skipped level</h3>
    <p>Body copy about audits and growth.</p>
    <img src="/img/one.png" alt="A screenshot of the audit dashboard">
    <img src="/img/two.png">
    <form><input type="text"><label for="email">Email</label><input id="email" type="email"></form>
    <iframe src="https://example.com/embed"></iframe>
    <a href="https://external.example/x">external</a>
  </main>
  <footer>Footer text <a href="/c">Home</a></footer>
</body>
</html>"""


@pytest.fixture
def parsed_fixture(html_fixture: str) -> PageFacts:
    return parser.parse_html(
        html_fixture,
        url="http://example.com/blog/post?utm=1",
        status_code=200,
        html_bytes=len(html_fixture.encode("utf-8")),
    )
