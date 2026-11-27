---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: a60f8e46820ea466ef0868a20e79d739_fa55b79be9fa11f1961f525400f8a581
    ReservedCode1: xSMadW58ZOOVQUdsA7wZtp+XwUHqF2DuHjimj1eGFx4cviVqKeZkLGSw3YQvQj0Bg/piaRLJDdbrWZdR/BDp9hh+WtMTIA6M1myJvxC12ROxszjClxKRNH4LUSc88ex3ob1b32uARFUeZEheMMh0hMSBf7c4W4wtSunZHFm+0Z8JG1/X3U0GqExs7Hk=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: a60f8e46820ea466ef0868a20e79d739_fa55b79be9fa11f1961f525400f8a581
    ReservedCode2: xSMadW58ZOOVQUdsA7wZtp+XwUHqF2DuHjimj1eGFx4cviVqKeZkLGSw3YQvQj0Bg/piaRLJDdbrWZdR/BDp9hh+WtMTIA6M1myJvxC12ROxszjClxKRNH4LUSc88ex3ob1b32uARFUeZEheMMh0hMSBf7c4W4wtSunZHFm+0Z8JG1/X3U0GqExs7Hk=
---

# Architecture — SEO Intelligence AI

**Version:** 1.3.0 · **Last reviewed:** 2026-11-27
Scope: how the shipped code in `D:\GitHub Profile\streamlit.io\seo-intelligence-ai` is actually structured.
Every statement below is derived from the source; anything merely planned is called out as such.

Deployment topology: the same `app.py` runs two ways — locally (`streamlit run app.py`, Python 3.12.10) and on
Streamlit Community Cloud at <https://hamid-seo-intelligence-ai.streamlit.app/> (repo
`hamids-ai-automations/seo-intelligence-ai`, branch `main`, entrypoint `app.py`, Python 3.14.10, streamlit
1.67.0). No architecture component is environment-specific: the cloud instance has no secrets configured and
starts on an empty SQLite file, so it exercises the offline-first path described in §1.

---

## 1. Design goals

1. **Offline-first.** Every page must produce a complete, useful result with no API keys and no outbound
   network: a bundled sample audit fills the dashboard, keyword/backlink/competitor figures are deterministic
   models, and the assistant falls back to a curated playbook.
2. **Optional enhancement, never a dependency.** Gemini and PageSpeed Insights improve fidelity when a key is
   present; absence degrades the result and is *labelled* rather than hidden (`source="estimate"`,
   `source="modelled"`, `modelled=True`).
3. **Testable logic, thin UI.** Streamlit-free logic lives in `modules/`; page modules only render. That is what
   makes `pytest` on `modules/parser.py` possible without a Streamlit runtime.
4. **Guard rails in the fetcher.** A user-supplied URL never reaches the network without scheme, size, timeout
   and private-host screening.

---

## 2. Layered structure

```
┌──────────────────────────────────────────────────────────────────────┐
│ app.py                                                               │
│   st.set_page_config(...)  →  st.navigation(<10 st.Page>)  →  run()  │
└──────────────────────────────────────────────────────────────────────┘
                                │
        ┌───────────────────────┴────────────────────────┐
        │ app_pages/  (render only, no business logic)    │
        │ home · auditor · pagespeed · keywords ·         │
        │ content · competitors · backlinks · assistant · │
        │ reports · settings                              │
        └───────────────────────┬────────────────────────┘
                                │ calls
        ┌───────────────────────┴────────────────────────┐
        │ modules/service.py  (page-facing orchestration) │
        │ run_audit · findings_rows · category_rows ·     │
        │ keyword_dashboard · content_analysis ·          │
        │ competitor_landscape · backlink_profile         │
        └───────┬───────────┬───────────┬─────────────────┘
                │           │           │
    ┌───────────┴──┐  ┌─────┴──────┐  ┌─┴───────────────┐
    │ analysis     │  │ data       │  │ presentation    │
    │ auditor.py   │  │ fetcher.py │  │ reporting.py    │
    │ parser.py    │  │ keywords.py│  │ ui/charts.py    │
    │ pagespeed.py │  │ content.py │  │ ui/components.py│
    │ llm.py       │  │ competitors│  │ ui/theme.py     │
    │ samples.py   │  │ backlinks  │  │ ui/state.py     │
    └──────────────┘  └─────┬──────┘  └─────────────────┘
                            │
                    ┌───────┴────────┐
                    │ database/db.py │  SQLite (WAL), schema v1
                    └───────┬────────┘
                            │
                    ┌───────┴──────────────┐
                    │ modules/config.py    │  single source of truth:
                    │ modules/models.py    │  weights, thresholds, paths,
                    └──────────────────────┘  frozen dataclasses
```

Dependency rule: `config`/`models` depend on nothing internal; `database` depends only on `config`;
`modules` analysis code depends on `config`/`models`/`database`; `app_pages` may call `service` and `ui` but
never `sqlite3` directly.

---

## 3. Request-to-report data flow

```
URL ─► fetcher.fetch / fetcher.fetch_robots / fetcher.fetch_sitemap
         ├─ normalize_url + origin_of: scheme ∈ ALLOWED_SCHEMES, host screened
         │  (private / loopback / link-local rejected → UnsafeURLError)
         ├─ MAX_FETCH_BYTES (2 MB) streamed cap, FETCH_TIMEOUT_SECONDS (12 s)
         └─ FetchResult(...)  — final URL, status, elapsed, bytes
                    │
                    ▼
            parser.parse_html  ──►  PageFacts (frozen dataclass)
                    │     url, final_url, status_code, html_bytes,
                    │     title, meta_description, meta_robots, canonical,
                    │     lang, viewport, h1 (tuple), headings ((level, text)),
                    │     images ((src, alt)), links, jsonld_blocks,
                    │     forms, unlabeled_inputs, untitled_iframes,
                    │     generic_anchor_text, social_tags, landmarks,
                    │     word_count, text_html_ratio, body_text,
                    │     has_https, source
                    ▼
            pagespeed.fetch_pagespeed → PageSpeedAttempt
                    └─ or estimate_pagespeed(...) → PageSpeedResult(source="estimate")
                    ▼
            auditor.build_audit(url, facts, target_keyword, pagespeed, context)
                    ├─ rules_for(category) → evaluate_rules (31 rules, see §5)
                    ├─ score_findings → category scores
                    ├─ normalise_score: `skip` excluded, then rescale over available points
                    └─ AuditResult(score, grade, categories, findings, facts, ...)
                    │
        ┌───────────┴─────────────┬────────────────────────┐
        ▼                         ▼                        ▼
  db.save_audit(payload)   reporting.to_*_bytes    pages render findings,
  (audits table, JSON)     (json / csv / pdf)      charts, priority queue
```

`service.run_audit(url, target_keyword="", *, sample_key="", strategy="mobile", allow_network=True,
check_pagespeed=True, persist=True) -> AuditRun` is the single façade the pages use. `AuditRun` carries
`audit`, `notices`, `robots_status`, `robots_text`, `sitemap_available`, `pagespeed_api_used`, `saved_id`, so a
page can show *what did not happen* (network blocked, PSI skipped) instead of a silently thinner audit.

Samples take a separate path: `sample_key` short-circuits the network entirely and feeds `modules/samples.py`
fixtures through the same parser/auditor, which is why the demo cannot be broken by the outside world.

---

## 4. Scoring model

### 4.1 Category weights (`modules/config.CATEGORY_WEIGHTS`)

| Category | Weight |
|---|---|
| Technical | 25 |
| On-page | 25 |
| Content | 20 |
| Performance | 15 |
| Accessibility | 10 |
| Crawlability | 5 |
| **Total** | **100** |

### 4.2 Status multipliers (`modules/auditor.STATUS_MULTIPLIER`)

| Status | Multiplier |
|---|---|
| `pass` | 1.0 |
| `warn` | 0.5 |
| `fail` | 1.0 (penalty is the lost point) |
| `skip` | excluded from the denominator |

`normalise_score` sums earned points over *available* points and rescales to 100, so a skipped check (e.g.
`perf_*` without a PSI key) never drags the score down — it simply shrinks the base.

### 4.3 Grades (`modules/config.GRADE_THRESHOLDS`)

| Grade | Minimum score |
|---|---|
| A | 90 |
| B | 80 |
| C | 70 |
| D | 60 |
| F | below 60 |

### 4.4 Thresholds the rules compare against (`modules/config`)

| Constant | Value |
|---|---|
| `TITLE_MIN` / `TITLE_MAX` | 30 / 60 |
| `META_MIN` / `META_MAX` | 70 / 160 |
| `CONTENT_MIN_WORDS` | 600 |
| `TEXT_HTML_RATIO_TARGET` | 15 % |
| `MAX_FETCH_BYTES` / `FETCH_TIMEOUT_SECONDS` | 2 MB / 12 s |
| `ALLOWED_SCHEMES` | `http`, `https` |
| `PSI_THRESHOLDS` | per-metric good / needs-improvement bands for LCP, CLS, INP, FCP, TTFB, TBT |

### 4.5 Prioritisation

`auditor.priority_score(finding)` combines severity rank with points at stake, and `auditor.prioritise()`
returns the findings ordered by it, so the Overview page can show "fix these first" instead of an alphabetical
rule dump. The order is recomputed from the audit payload, never stored.

---

## 5. Rule catalogue (31 rules)

`strong` severity = `critical` where a failure invalidates the page for search; points per category sum to the
weights in §4.1.

### Technical — 25 pts (6 rules)

| ID | Title | Severity | Pts |
|---|---|---|---|
| `tech_https` | HTTPS enforced | critical | 5 |
| `tech_canonical` | Canonical URL declared | high | 4 |
| `tech_robots_meta` | Not blocked by meta robots | critical | 8 |
| `tech_viewport` | Mobile viewport declared | high | 3 |
| `tech_structured_data` | Structured data (JSON-LD) present | medium | 3 |
| `tech_lang` | HTML lang attribute present | medium | 2 |

### On-page — 25 pts (7 rules)

| ID | Title | Severity | Pts |
|---|---|---|---|
| `onpage_title_present` | Title tag present | critical | 6 |
| `onpage_title_length` | Title length in 30–60 chars | medium | 3 |
| `onpage_meta_present` | Meta description present | high | 6 |
| `onpage_meta_length` | Meta description in 70–160 chars | low | 2 |
| `onpage_single_h1` | Exactly one H1 | high | 4 |
| `onpage_heading_hierarchy` | No skipped heading levels | low | 2 |
| `onpage_social_tags` | Open Graph / Twitter card tags | low | 2 |

### Content — 20 pts (6 rules)

| ID | Title | Severity | Pts |
|---|---|---|---|
| `content_word_count` | Body copy ≥ 600 words | high | 6 |
| `content_text_ratio` | Text-to-HTML ratio ≥ 15 % | medium | 4 |
| `content_keyword_title` | Target keyword in title | medium | 3 |
| `content_keyword_h1` | Target keyword in H1 | low | 2 |
| `content_keyword_description` | Target keyword in meta description | low | 2 |
| `content_keyword_density` | Keyword density in a sane band | medium | 3 |

### Performance — 15 pts (4 rules) — requires PSI or the estimator

| ID | Title | Severity | Pts |
|---|---|---|---|
| `perf_lcp` | Largest Contentful Paint in band | high | 5 |
| `perf_cls` | Cumulative Layout Shift in band | medium | 4 |
| `perf_inp` | Interaction to Next Paint in band | medium | 3 |
| `perf_page_weight` | Transferred page weight acceptable | low | 3 |

### Accessibility — 10 pts (5 rules)

| ID | Title | Severity | Pts |
|---|---|---|---|
| `a11y_image_alt` | Every image has alt text | high | 4 |
| `a11y_form_labels` | Every form control is labelled | high | 2 |
| `a11y_anchor_text` | Descriptive anchor text | medium | 2 |
| `a11y_iframe_title` | Iframes carry a title | medium | 1 |
| `a11y_landmarks` | Landmark regions present | low | 1 |

### Crawlability — 5 pts (3 rules)

| ID | Title | Severity | Pts |
|---|---|---|---|
| `crawl_robots` | robots.txt reachable and permissive | high | 2 |
| `crawl_sitemap` | sitemap.xml discoverable | medium | 2 |
| `crawl_internal_links` | Healthy internal linking | medium | 1 |

> The `modules/auditor.py` docstring still says "25 explicit rules"; the live registry has 31. The table above
> reflects `RULES` as executed. (Tracked in PROJECT_PROGRESS.md §5.6.)

---

## 6. Data model (`modules/models.py`)

Frozen dataclasses plus two small non-dataclass shapes, no ORM, no Pydantic in the request path.

| Type | Module | Role |
|---|---|---|
| `FetchResult` | `fetcher` | `url, final_url, ok, status_code, text, html_bytes, error, elapsed_ms` |
| `UnsafeURLError` | `fetcher` | Raised when a URL fails scheme / host screening |
| `PageFacts` | `models`, built by `parser.parse_html` | Every input the rules read — field list in §3 |
| `PageSpeedResult` | `models` | `url, strategy, performance_score, metrics, source ∈ {psi, estimate}, fetched_at, note` |
| `PageSpeedAttempt` | `pagespeed` | `result` + `error`, so the UI can say *why* measurement failed |
| `Finding` | `models` | `rule_id, category, severity, title, detail, recommendation, points, status, evidence, reference` |
| `CategoryScore` | `models` | Per-category earned / available / weight, rolled up to a grade |
| `AuditResult` | `models` | `url, target_keyword, grade, score, categories, findings, facts, pagespeed, created_at, source` |
| `AuditContext` | `auditor` | Non-page inputs: `target_keyword, robots_status, robots_note, sitemap_available, sitemap_note, pagespeed` |
| `Rule` | `auditor` | Registry entry: id, category, severity, points, title, checker |
| `KeywordIdea` / `KeywordPlan` | `models` | Planner output: seed, market, language, niche, clusters, ideas |
| `ContentAnalysis` / `HeadingIssue` | `models` | Draft metrics (word count, density, reading ease) and outline problems |
| `ContentBrief` | `models` | Brief builder output consumed by the Content page and reports |
| `CompetitorSnapshot` / `BacklinkProfile` | `models` | Competitive score payload / authority + referring-domain payload |
| `KeyStatus` / `LLMAnswer` | `llm` | Masked key availability; assistant reply plus its provenance |
| `SampleSite` | `samples` | Bundled demo fixture (`SAMPLE_SITES`, `SAMPLE_LABELS`, `get_sample`, `sample_urls`) |

`models.audit_from_dict()` rehydrates a stored `AuditResult` from the JSON payload (used by
`app_pages/reports.py`), so the Reports page can rebuild a PDF/CSV without re-fetching the site — the database
is the source of truth for history.

---

## 7. Persistence (`database/db.py`, `SCHEMA_VERSION = 1`)

One connection per call, `journal_mode=WAL`, `foreign_keys=ON`, rows as `sqlite3.Row` → dict, parameterised
SQL only, bounded reads. Schema:

| Table | Columns |
|---|---|
| `audits` | `id, url, final_url, target_keyword, score, grade, source, payload, created_at` (+ index on `created_at DESC`) |
| `keyword_plans` | `id, seed, market, language, niche, ideas, payload, created_at` |
| `content_briefs` | `id, primary_keyword, intent, payload, created_at` |
| `competitor_snapshots` | `id, domain, score, source, payload, created_at` |
| `backlink_profiles` | `id, domain, referring_domains, authority_score, payload, created_at` |
| `settings` | `key, value, updated_at` (holds `schema_version`) |

`payload` columns hold the serialised dataclass; scalar columns exist purely for cheap history listings and
the Overview chart. Helpers: `save_audit`, `list_audits`, `get_audit`, `delete_audit`, `save_keyword_plan`,
`save_content_brief`, `save_competitor_snapshot`, `save_backlink_profile`, `set_setting`, `get_setting`,
`all_settings`, `table_counts`, `database_size_kb`, `reset_demo_data`, `init_db`.

`app.py` calls `db.init_db()` defensively at startup — a failure there degrades to "no history" rather than a
crash.

---

## 8. Secrets and configuration resolution

Priority: **environment variable → `st.secrets` → missing**, implemented by `modules.llm.resolve_secret`.

| Key | Consumer | Absence behaviour |
|---|---|---|
| `GEMINI_API_KEY` | `llm.ask()` | Falls back to `offline_answer` playbook |
| `PAGESPEED_API_KEY` | `pagespeed.fetch_pagespeed` | `estimate_pagespeed` + `source="estimate"` |
| `OPENAI_API_KEY` | `llm.key_statuses()` only | Status shows missing; no request is ever made |

Rules enforced in code: keys are never written to SQLite, never logged, never rendered — Settings shows a
boolean and a masked hint only. `.streamlit/secrets.toml` is git-ignored; `.streamlit/secrets.toml.example`
documents the keys.

---

## 9. UI layer

| Module | Responsibility |
|---|---|
| `ui/theme.py` | `inject` (theme tokens + dense-dashboard CSS), `hero`, `section`, `badge`, `footer`, `sidebar_identity`, `grade_color`, `severity_color` |
| `ui/components.py` | `kpi_strip`, `score_ring`, `finding_cards`, `summary_block`, `severity_counts`, `provenance`, `notices`, `priority_note`, `top_actions`, `empty_state` |
| `ui/charts.py` | Pure functions returning **Apache ECharts option dicts**, drawn with `st.echarts_chart`; no plotting library dependency, unit-testable without a Streamlit runtime |
| `ui/state.py` | Session-state keys and accessors: `ACTIVE_RUN_KEY`, `active_run`, `set_active_run`, `ensure_active_run`, `network_allowed`, `defaults`, `DEFAULT_SETTINGS`, `DEFAULT_SAMPLE` |

Navigation is explicit (`st.navigation` + `st.Page`), grouped as **Audit** (Overview, SEO Auditor, PageSpeed &
Performance), **Growth** (Keyword Intelligence, Content Intelligence, Competitor Analysis, Backlink &
Authority), **Assist** (Reports, AI SEO Assistant) and **Configure** (Settings & Integrations). `app.py` only
configures the page and runs the navigation; it contains no feature logic.

---

## 10. Guard rails

| Layer | Rail |
|---|---|
| `fetcher` | Scheme allow-list, private/loopback/link-local host rejection, 2 MB cap, 12 s timeout, redirect handling recorded in `final_url` |
| `parser` | Body text truncated at 20 000 chars before analysis |
| `auditor` | Unknown rule statuses never inflate score; `skip` excluded from denominator |
| `database` | Bound parameters, bounded list limits, WAL, per-call connections |
| `reporting` | All text escaped for ReportLab's Paragraph mini-XML before PDF build |
| `llm` | 45 s timeout, exception-swallowing `ask()`, offline fallback, no key persistence |
| CI | Asserts `secrets.toml` is untracked and that `data/` is not created inside the repo |

---

## 11. Extension points

- **New rule:** append to `RULES` in `modules/auditor.py`, keep category points summing to the category weight
  (add a test asserting the invariant), then optionally expose it in `ui/charts.SEVERITY_HEX` colouring.
- **New metric source:** implement a `source="…"`-tagged result type consumed by `build_audit`; never mutate
  `PageFacts` from a page.
- **New page:** add an `app_pages/*.py` that only renders, register it in `app.py`, and add it to
  `scripts/smoke_pages.py` so CI covers it.
- **New export format:** add a `to_*_bytes` in `modules/reporting.py` plus a `st.download_button`; keep all
  serialisation out of the page modules.
- **Real Search Console / Analytics data:** would require a new client module, an OAuth flow and new settings
  keys — **none of this exists today** (see PROJECT_PROGRESS.md §5.4).
*（内容由AI生成，仅供参考）*
