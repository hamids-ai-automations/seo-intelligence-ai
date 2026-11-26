"""Parser contract tests.

The parser is the only layer that reads untrusted HTML, so these tests pin the
fields the scoring rules depend on: metadata, heading outline, media/alt data,
link inventory and the text-density signals.
"""

from __future__ import annotations

import pytest

from modules import parser


def test_title_and_description_are_normalised(parsed_fixture) -> None:
    assert parsed_fixture.title == "Reliable SEO Audits for SaaS Teams"
    assert parsed_fixture.meta_description == "Audit crawlability, on-page and content in one pass."


def test_head_and_html_attributes(parsed_fixture) -> None:
    assert parsed_fixture.meta_robots == "noindex, follow"
    assert parsed_fixture.canonical == "/pricing"
    assert parsed_fixture.lang == "en"
    assert parsed_fixture.viewport == "width=device-width, initial-scale=1"


def test_heading_outline_keeps_source_levels(parsed_fixture) -> None:
    assert parsed_fixture.h1 == ("SEO audits that ship",)
    assert parsed_fixture.headings == ((1, "SEO audits that ship"), (3, "Skipped level"))


def test_images_capture_missing_alt_as_empty_string(parsed_fixture) -> None:
    assert parsed_fixture.images == (
        ("/img/one.png", "A screenshot of the audit dashboard"),
        ("/img/two.png", ""),
    )


def test_links_preserve_href_and_anchor_text(parsed_fixture) -> None:
    assert len(parsed_fixture.links) == 4
    assert parsed_fixture.links[0] == ("/a", "Read more")
    assert ("https://external.example/x", "external") in parsed_fixture.links


def test_accessibility_and_crawl_signals(parsed_fixture) -> None:
    assert parsed_fixture.forms == 1
    assert parsed_fixture.unlabeled_inputs == 1
    assert parsed_fixture.untitled_iframes == 1
    assert parsed_fixture.generic_anchor_text == 2  # "Read more" + "click here"
    assert parsed_fixture.social_tags == 2  # og:title + twitter:card
    assert parsed_fixture.jsonld_blocks == 1
    assert parsed_fixture.landmarks >= 2  # header + main + footer


def test_text_metrics(parsed_fixture) -> None:
    assert parsed_fixture.word_count > 0
    assert 0.0 < parsed_fixture.text_html_ratio <= 100.0
    assert "SEO audits that ship" in parsed_fixture.body_text


def test_https_is_derived_from_the_scheme(parsed_fixture) -> None:
    assert parsed_fixture.has_https is False
    secure = parser.parse_html("<html><head><title>t</title></head></html>", url="https://example.com")
    assert secure.has_https is True


def test_final_url_defaults_to_requested_url(parsed_fixture) -> None:
    assert parsed_fixture.final_url == "http://example.com/blog/post?utm=1"
    redirected = parser.parse_html("<html></html>", url="http://a.test", final_url="https://b.test")
    assert redirected.final_url == "https://b.test"


def test_source_is_explicit(parsed_fixture) -> None:
    assert parsed_fixture.source == "live"
    tagged = parser.parse_html("<html></html>", url="https://example.com", source="sample:novastore")
    assert tagged.source == "sample:novastore"


def test_absolute_links_resolve_relative_hrefs(parsed_fixture) -> None:
    resolved = parser.absolute_links(parsed_fixture, limit=10)
    assert resolved[0] == "http://example.com/a"
    assert "https://external.example/x" in resolved


def test_absolute_links_honours_limit_and_missing_base() -> None:
    many = parser.parse_html(
        "<a href='/1'>1</a><a href='/2'>2</a><a href='/3'>3</a>", url="https://ex.com"
    )
    assert parser.absolute_links(many, limit=2) == ["https://ex.com/1", "https://ex.com/2"]

    no_base = parser.parse_html("<a href='/x'>x</a>", url="")
    assert parser.absolute_links(no_base) == []


def test_empty_document_is_safe() -> None:
    facts = parser.parse_html("", url="https://example.com")
    assert facts.title == ""
    assert facts.word_count == 0
    assert facts.headings == ()
    assert facts.images == ()
    assert facts.has_https is True


@pytest.mark.parametrize(
    ("text", "expected"),
    [("", 0), ("   ", 0), ("one two  three\nfour", 4), ("single", 1)],
)
def test_count_words(text: str, expected: int) -> None:
    assert parser.count_words(text) == expected


@pytest.mark.parametrize(("raw", "expected"), [("  a\n\n b  ", "a b"), ("", ""), ("single", "single")])
def test_squash_collapses_whitespace(raw: str, expected: str) -> None:
    assert parser.squash(raw) == expected


def test_script_and_style_content_is_not_counted_as_body_text() -> None:
    html = """<html><head><title>t</title><style>.a{color:red}</style>
    <script>var noise = 'should not be counted';</script></head>
    <body><p>Real editorial copy lives here.</p></body></html>"""
    facts = parser.parse_html(html, url="https://example.com")
    assert "noise" not in facts.body_text
    assert "color:red" not in facts.body_text
    assert "Real editorial copy" in facts.body_text
