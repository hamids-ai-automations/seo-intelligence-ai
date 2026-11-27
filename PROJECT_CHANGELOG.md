---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: a60f8e46820ea466ef0868a20e79d739_f3d7b0a8e9fa11f1961f525400f8a581
    ReservedCode1: +MJbMhW2WzQ1w0DklXPzORMdJ2pNEF1bTScv0lGa8nRIEjXgouqAYaATffsHvUxvxGKLyMrOA+Qsi9DxceeCoK0jPdg08ny2MS8WUwLvnBSfVryJUVRIFmjaHDuJqjyvi5jdz01+QAQD4v/XmMtXAJIczOZafHr/iWbIXbdcVO1dzdJ0dDUQ2vjKeW8=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: a60f8e46820ea466ef0868a20e79d739_f3d7b0a8e9fa11f1961f525400f8a581
    ReservedCode2: +MJbMhW2WzQ1w0DklXPzORMdJ2pNEF1bTScv0lGa8nRIEjXgouqAYaATffsHvUxvxGKLyMrOA+Qsi9DxceeCoK0jPdg08ny2MS8WUwLvnBSfVryJUVRIFmjaHDuJqjyvi5jdz01+QAQD4v/XmMtXAJIczOZafHr/iWbIXbdcVO1dzdJ0dDUQ2vjKeW8=
---

# Changelog — SEO Intelligence AI

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

**Note on dates:** the repository history starts at `0cc3aaa` (initial commit, 2026-11-27), which squashes
the pre-publication build; the entries below therefore describe what is *in the code* rather than rebaseable
commits. Everything from `[1.2.0]` onwards is a real, addressable commit.

---

## [1.3.0] — 2026-11-27

Hosted release. No application code changed: rulebook, scoring, pages and dependencies are identical to 1.2.0,
so audit scores from a local run and from the hosted instance remain directly comparable. What changes is that
the app is now reachable without a local install. This entry is documentation-only — it records a deployment
performed through the Streamlit Community Cloud console, not a code commit.

**Live instance: <https://hamid-seo-intelligence-ai.streamlit.app/>**

### Added

- Streamlit Community Cloud deployment — repo `hamids-ai-automations/seo-intelligence-ai`, branch `main`,
  main file `app.py`; the platform provisioned Python 3.14.10 and resolved streamlit 1.67.0. Build succeeded
  (`Python dependencies were installed` → `Processed dependencies!` → `Uvicorn started on :::8501`) and the
  Overview page was confirmed rendering in a browser.
- A live-demo badge and labelled link at the top of `README.md`, plus a `Hosted demo` / `Hosted data` pair in
  the Status table.
- `DEPLOYMENT_STATUS.md` §5.1 now records the settings the deployment actually used, §7 is a resolved
  checklist, and a new §8 covers live-instance operations (empty database on start, ephemeral disk, no secrets
  configured, agent API still enabled).

### Changed

- `DEPLOYMENT_STATUS.md` — verdict moved from "published and CI-green, not hosted" to "published, CI-green and
  deployed"; the status board row "Hosted deployment" flipped from ❌ Pending to ✅ Live with the URL; the
  environment matrix now separates the local dev runtime (Python 3.12.10) from the hosted runtime (Python
  3.14.10) and records the declared 3.12 target.
- `README.md` — the Deployment section describes the existing instance instead of the console steps that were
  still pending; the claim that nothing in the repository is a live service has been removed.
- `PROJECT_PROGRESS.md` — the hosted-deployment gap is marked resolved with the live URL and the build evidence.
- `docs/ARCHITECTURE.md` — version/date stamp bumped to 1.3.0 with a pointer to the live instance; the
  deployment topology note now reflects Community Cloud.

### Verified

- Overview renders on the hosted instance: 58/100 score, 31 rules evaluated, 4 historical audits, 14 pages in
  the sidebar — i.e. the bundled sample audit works with no keys and no local data.
- Non-blocking build warning, recorded rather than fixed: `WARN: More than one requirements file detected in
  the repository` (`requirements.txt` + `requirements-dev.txt`). The platform selected one, the build and app
  start were unaffected.

### Known, still open

- `/overview` still returns 404 — Overview is the `default=True` page and is served at `/` (see
  `PROJECT_PROGRESS.md` §5.9). Unchanged by the deployment.
- `assets/screenshots/` is still untracked in the working tree; unrelated to hosting, but the README images
  will not resolve on GitHub until it is committed.
- The hosted instance runs keyless, so the PageSpeed and Gemini paths stay inactive there.

---

## [1.2.0] — 2026-11-27

Publication and evidence release. No application code changed: rulebook, scoring and page behaviour are
identical to 1.1.0, so audit scores remain directly comparable. What changes is what the repository *proves*.

### Added

- `assets/screenshots/` — 13 full-page captures, one per page (`01-overview.png` … `13-about.png`), taken
  from the running app at 1600×1000 viewport with the bundled sample audit loaded and no API keys configured.
  `/content` and `/competitors` are shown in their designed empty states rather than with mocked data.
- A `Status` block in `README.md` recording repository URL, CI state, the still-pending hosted deployment and
  the canonical app root.

### Changed

- `README.md` — the screenshot section is now thirteen real embedded images with captions, replacing the
  placeholder filename table; the deployment section records that the GitHub push is done and only the
  Streamlit Cloud console steps remain.
- `DEPLOYMENT_STATUS.md` — verdict rewritten from "runnable locally, not published" to "published and
  CI-green, not hosted"; the readiness matrix, checklist, post-deploy smoke probe (`/` instead of
  `/overview`) and "what would move this to deployed" list were all corrected.
- `PROJECT_PROGRESS.md` — §5.1 (no Git history) and §5.3 (screenshots missing) marked resolved; new §5.9
  documents the `/overview` 404 routing quirk.

### Published

- Source: <https://github.com/hamids-ai-automations/seo-intelligence-ai>, first commit `0cc3aaa`, 13 pages,
  95 tests. GitHub Actions `CI` is green (ruff → pytest → 13-page render smoke → secrets guard).

### Known, still open

- ~~Streamlit Community Cloud deployment is **not** done — it needs an interactive GitHub OAuth login.~~
  **Resolved in [1.3.0]** — live at <https://hamid-seo-intelligence-ai.streamlit.app/>.
- `/overview` returns 404 because Overview is the `default=True` page and is served at `/` (see
  `PROJECT_PROGRESS.md` §5.9). Still open, unchanged by the deployment.

---

## [1.1.0] — 2026-11-27

Closes the three missing pages from the original brief, the confirmed PageSpeed label defect, and the
parser-only test gap. Navigation goes from 10 to 13 pages; the audit rulebook is untouched, so scores are
directly comparable with 1.0.0.

### Added

- `app_pages/technical.py` (route `/technical`, *Audit* group) — **Technical SEO Analyzer**. Renders the
  `technical` family (6 checks, 25 points) from the active audit: category score gauge, earned-vs-available
  bars per check, a crawl-facts table (status code, redirect hops, canonical, robots directives, HTTPS,
  JSON-LD blocks, social tags) and robots.txt / sitemap state, plus the same run-audit form as the auditor page.
- `app_pages/onpage.py` (route `/on-page`, *Audit* group) — **On-Page SEO Analyzer**. Renders the `on_page`
  family (7 checks, 25 points) with a SERP snippet preview, a field-length table scored against
  `TITLE_MIN/MAX` and `META_MIN/MAX`, the heading outline, and the `content_keyword_*` placements computed
  from the audited page.
- `app_pages/about.py` (route `/about`, own *About* group) — **About Developer**. Author card built from
  `modules/config.py` (`AUTHOR_NAME`, `GITHUB_URL`, `PORTFOLIO_URL`, `REPO_URL`, `APP_VERSION`), a live
  rubric table read from `modules/auditor.RULES` (so the displayed rule/point counts cannot drift), installed
  package versions, and the verification commands.
- `modules/pagespeed.py` — `is_measured()` and `source_label()` helpers mapping `source` → display label
  (`psi` → "API", `estimate` → "Heuristic", anything else → "None").
- `tests/test_scoring.py` — 100-point invariants (rule points sum to 100, per-category sums equal the declared
  weights 25/25/20/15/10/5), `normalise_score` boundaries and skip-rescaling, grade-band edges.
- `tests/test_fetcher.py` — scheme allow-list, private/loopback/CGNAT rejection, byte-budget and
  redirect handling in `modules/fetcher.py`.
- `tests/test_reporting.py` — JSON/CSV/PDF byte exports, CSV UTF-8 BOM, PDF Latin-1 safety for typographic
  characters, `write_report_files` directory creation.
- `tests/test_pagespeed_source.py` — locks the source → label mapping that caused the 1.0.0 defect.

### Changed

- `app.py` — navigation is now 5 groups / 13 pages; `/technical` and `/on-page` sit in the *Audit* group,
  `/about` in its own *About* group. Existing 10 pages and their routes are unchanged.
- `scripts/smoke_pages.py` — render gate extended from 10 to 13 pages, so CI now fails if any of the new
  pages stops rendering.
- `README.md`, `PROJECT_PROGRESS.md`, `DEPLOYMENT_STATUS.md`, this changelog — page counts, test counts
  (21 → 95), defect statuses and verification logs updated to the re-run evidence.

### Fixed

- **PageSpeed KPI label (1.0.0 known issue).** `app_pages/pagespeed.py` compared `result.source == "api"`
  while `modules/pagespeed.py` reports `"psi"` for measured responses, so a real PageSpeed Insights result was
  always captioned *Heuristic*. The page now calls `pagespeed.source_label()`; the literal comparison is gone.
- `app_pages/technical.py` mixed `int` and `str` cells inside the crawler-signal table, which made Streamlit
  fall back from Arrow serialisation and print a type-mixing warning on every render. Columns are now
  uniformly `str`.

### Verification

```
$ ruff check .                      -> All checks passed
$ pytest                            -> 95 passed
$ python scripts/smoke_pages.py     -> ALL PAGES RENDER (13 pages + entrypoint)
```

---

## [Unreleased]

### Added

- `docs/ARCHITECTURE.md` — layered architecture, request-to-report data flow, the complete 31-rule catalogue
  with severities and points, data model, SQLite schema, configuration resolution, guard rails and extension
  points.
- `.github/workflows/ci.yml` — GitHub Actions job on Python 3.12: install `requirements-dev.txt`, assert the
  runtime imports load, fail if `.streamlit/secrets.toml` is committed, `ruff check`, `pytest`, and the
  `AppTest` render gate via `scripts/smoke_pages.py`, then assert `data/` was not created inside the repo.
- `.streamlit/secrets.toml.example` — documented template for `GEMINI_API_KEY`, `PAGESPEED_API_KEY` and
  `OPENAI_API_KEY`, including the env-var → `st.secrets` → missing resolution order and the offline behaviour
  when a key is absent.
- `PROJECT_PROGRESS.md` — verified status per page and per module, verification evidence, honest gap list.
- `DEPLOYMENT_STATUS.md` — local/CI/hosting status board, environment matrix, pre-deployment checklist,
  verification log and deployment runbook.
- `PROJECT_CHANGELOG.md` — this file.

### Fixed

- Nothing at the time. This pass was documentation and CI only; see `1.1.0` above for the subsequent code
  changes (three new pages, the PageSpeed label fix, and the expanded test suite).

### Known issues recorded (not fixed)

- ~~PageSpeed page labels a real PageSpeed Insights result as "Heuristic"~~ — **fixed in 1.1.0**.
- `modules/auditor.py` docstring says "25 explicit rules"; the registry defines 31.
- ~~`modules/auditor.py` claims a unit test asserts the points-sum invariant~~ — **now covered by
  `tests/test_scoring.py`** (the stale "25 explicit rules" docstring is still open).
- `requirements.txt` declares `pandas`, `numpy`, `altair`, `pydantic`; no module imports them.

---

## [1.0.0] — initial build (undated, pre-Git)

The state of the application as found in the working tree on 2026-11-26.

### Added — application

- **Entry point** `app.py`: `st.set_page_config`, tolerant `db.init_db()` call, and `st.navigation` over ten
  `st.Page` routes in four groups (Audit / Growth / Assist / Configure).
- **Overview** (`app_pages/home.py`): score and grade KPIs, category breakdown, priority queue of actions,
  provenance badges, history chart from stored audits, recent-audit list, quick-audit form; lazily generates a
  bundled sample audit on an empty database.
- **SEO Auditor** (`app_pages/auditor.py`): run an audit against a live URL or one of three bundled sample
  sites; cards / table / all-rules / page-facts views; JSON + CSV export.
- **PageSpeed & Performance** (`app_pages/pagespeed.py`): Core Web Vitals with threshold bands, re-measure,
  performance-related findings, "why is this missing" notices.
- **Keyword Intelligence** (`app_pages/keywords.py`): deterministic plan generation (intent, cluster,
  difficulty, volume, CPC, opportunity), cluster rollup, CSV export, persistence, hand-off to Content.
- **Content Intelligence** (`app_pages/content.py`): draft analysis (word count, keyword density, Flesch
  reading ease, heading issues) and brief builder with Markdown download and persistence.
- **Competitor Analysis** (`app_pages/competitors.py`): same rubric applied to up to five domains, comparison
  and category-gap tables, modelled fallback when a domain cannot be fetched.
- **Backlink & Authority** (`app_pages/backlinks.py`): modelled authority score, referring domains, anchor
  mix, growth series, health notes, outreach playbook — all values explicitly labelled as modelled.
- **AI SEO Assistant** (`app_pages/assistant.py`): Gemini-backed answers when a key is present, curated
  offline playbook otherwise; audit context can be attached to the question.
- **Reports** (`app_pages/reports.py`): rebuild stored audits, download PDF / CSV / JSON, write files to disk.
- **Settings & Integrations** (`app_pages/settings.py`): integration status with masked key hints, network
  default, database statistics, sample-data reset.

### Added — logic (`modules/`)

- `config.py`: single source of truth — category weights (25/25/20/15/10/5), grade thresholds (A90/B80/C70/D60),
  title/meta/content/ratio thresholds, PSI thresholds, supported markets and languages, paths, brand metadata.
- `models.py`: frozen dataclasses (`PageFacts`, `Finding`, `CategoryScore`, `AuditResult`, `PageSpeedResult`,
  `KeywordIdea`, `KeywordPlan`, `ContentAnalysis`, `HeadingIssue`, `ContentBrief`, `CompetitorSnapshot`,
  `BacklinkProfile`) plus `audit_from_dict` for rehydration.
- `fetcher.py`: guarded HTTP — `ALLOWED_SCHEMES`, private/loopback/link-local rejection, 2 MB cap, 12 s
  timeout, `fetch`, `fetch_robots`, `fetch_sitemap`, `sitemap_declared`.
- `parser.py`: BeautifulSoup → `PageFacts` (title, meta, canonical, robots, lang, viewport, heading outline,
  images with alt, links, JSON-LD count, form labelling, iframe titles, landmarks, social tags, word count,
  text-to-HTML ratio, HTTPS), with body text truncated at 20 000 characters.
- `auditor.py`: 31 rules across 6 categories, status multipliers (pass 1.0 / warn 0.5 / fail 1.0 / skip
  excluded), `normalise_score` rescaling, `grade_for`, `priority_score`, `prioritise`.
- `pagespeed.py`: PageSpeed Insights client plus deterministic `estimate_pagespeed` fallback, metric banding,
  `PageSpeedAttempt` error surfacing.
- `keywords.py`: deterministic keyword planner (`build_plan`, `generate_ideas`, `cluster_rollup`,
  `opportunity_score`, `intent_mix`).
- `content.py`: `analyze_content`, `reading_ease`, `keyword_density`, `heading_issues`, `build_brief`,
  `brief_to_markdown`, title/meta suggestions.
- `competitors.py`: `analyze_domain`, `analyze_many`, `modelled_snapshot`, comparison and gap rows, takeaways.
- `backlinks.py`: `build_profile`, `growth_series`, `anchor_rows`, `health_notes`, `outreach_playbook`.
- `llm.py`: `resolve_secret` (env → `st.secrets`), Gemini call with a 45 s timeout, exception-swallowing
  `ask()`, `offline_answer` playbook, `key_statuses`, `mask_secret`, `health_check`.
- `reporting.py`: payload builder plus JSON / UTF-8-BOM CSV / ReportLab A4 PDF serialisation and
  `write_report_files` (creates its target directory).
- `service.py`: page-facing orchestration — `run_audit` returning `AuditRun` (`audit`, `notices`,
  `robots_status`, `robots_text`, `sitemap_available`, `pagespeed_api_used`, `saved_id`), `findings_rows`,
  `category_rows`, keyword / content / competitor / backlink helpers, `slugify`.
- `samples.py`: three bundled sample sites so the demo works with no network.

### Added — presentation (`ui/`)

- `theme.py`, `components.py`, `charts.py`, `state.py`; charts are plain ECharts option dicts rendered with
  `st.echarts_chart`, so no plotting dependency is required.
- `.streamlit/config.toml`: dense-dashboard theme with light and dark palettes, `headless = true`,
  `enableAgentApi = true`, `gatherUsageStats = false`.

### Added — persistence (`database/`)

- `db.py`: SQLite with WAL, per-call connections, parameterised SQL, bounded reads, schema version 1 and six
  tables (`audits`, `keyword_plans`, `content_briefs`, `competitor_snapshots`, `backlink_profiles`,
  `settings`).

### Added — tests and tooling

- `tests/test_parser.py`: 21 tests covering title/meta/heading outline, image alt, links, accessibility
  counts, text metrics, HTTPS detection, empty documents and helper functions.
- `scripts/smoke_pages.py`: `streamlit.testing.v1.AppTest` render gate for the entry point and all ten pages.
- `pyproject.toml` (ruff: line length 110, rules E/F/I/UP/B/C4 with E501 ignored; pytest: `testpaths=tests`,
  `-q`), `requirements.txt`, `requirements-dev.txt`, `.gitignore`, `.gitattributes`, MIT `LICENSE` (© 2026
  Muhammad Hamid).

### Verified at 1.0.0

- `ruff check .` → all checks passed.
- `pytest` → 21 passed.
- `scripts/smoke_pages.py` → 10 pages + entry point render without exceptions.
- Local HTTP probe → `/_stcore/health` `200 ok` and all ten routes `200`.

### Not included at 1.0.0

- Git repository / remote, screenshots, CI (all addressed or tracked above).
- Google Search Console, Google Analytics, Google Ads integrations.
- Standalone Technical SEO Analyzer and On-Page SEO Analyzer pages (their checks live inside the audit
  categories); no About-the-Developer page.
- Tests for the auditor, service, reporting or database layers.

---

## Versioning policy going forward

- **MAJOR** — changes to the scoring model that would make historical scores incomparable (weights, rule
  points, grade thresholds) or a SQLite schema migration.
- **MINOR** — new pages, new rules, new exports, new integrations (all additive).
- **PATCH** — fixes that do not change scores or schema (labels, copy, guard-rail bugs).

Scores are only comparable within a MAJOR version; the audit payload stores the rules that produced it, so old
records keep their original findings even after the rulebook changes.
*（内容由AI生成，仅供参考）*
