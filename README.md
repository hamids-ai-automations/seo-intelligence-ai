---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: a60f8e46820ea466ef0868a20e79d739_eb52be59e9fa11f1961f525400f8a581
    ReservedCode1: U9cxipT1hjvnawc2nfjaVyBInAkedlz5U2B6SyNpX0/uH7ZqbKWCN5XsOR50hXavweEpmjYh/2nYFSQERE63rkSbeTzgydV4wARL6VQL+LI/9+xezeQiJx31yDJ+vfKhY/ULNB+qgWdTDxs/BsQ62uKwGM/kcNDhJk68/N//NEuigjPryZZnIEhe4/A=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: a60f8e46820ea466ef0868a20e79d739_eb52be59e9fa11f1961f525400f8a581
    ReservedCode2: U9cxipT1hjvnawc2nfjaVyBInAkedlz5U2B6SyNpX0/uH7ZqbKWCN5XsOR50hXavweEpmjYh/2nYFSQERE63rkSbeTzgydV4wARL6VQL+LI/9+xezeQiJx31yDJ+vfKhY/ULNB+qgWdTDxs/BsQ62uKwGM/kcNDhJk68/N//NEuigjPryZZnIEhe4/A=
---

# SEO Intelligence AI

[![Live demo](https://img.shields.io/badge/live%20demo-hamid--seo--intelligence--ai.streamlit.app-FF4B4B?logo=streamlit&logoColor=white)](https://hamid-seo-intelligence-ai.streamlit.app/)

**▶ Live demo — <https://hamid-seo-intelligence-ai.streamlit.app/>**
Hosted on Streamlit Community Cloud. No install, no API keys, no sign-in: the app opens on the Overview page.

> AI-powered website audit & growth intelligence — an offline-first Streamlit workspace by Muhammad Hamid.

SEO Intelligence AI audits a public page against a **31-rule, 100-point SEO rubric**, explains every point
it deducted, and then carries the same audit into performance, keyword, content, competitor and backlink
workflows. Every number the app shows is labelled with its provenance: a real fetch, a bundled sample, a
deterministic model, or a measured PageSpeed Insights call.

The app is designed to be **fully demonstrable with no API keys and no network**: three bundled sample
sites ship with the repo, and every modelled data source is tagged as modelled instead of pretending to be
measured.

---

## Status

| | |
|---|---|
| **Repository** | [hamids-ai-automations/seo-intelligence-ai](https://github.com/hamids-ai-automations/seo-intelligence-ai) — public, first commit `0cc3aaa` |
| **CI** | Green — `.github/workflows/ci.yml` runs `ruff check`, `pytest` (95 tests) and a headless render gate over all 13 pages |
| **Hosted demo** | **Live** — <https://hamid-seo-intelligence-ai.streamlit.app/> on Streamlit Community Cloud (repo `hamids-ai-automations/seo-intelligence-ai`, branch `main`, entrypoint `app.py`; Python 3.14.10, streamlit 1.67.0) |
| **Hosted data** | The cloud instance starts on a **fresh, empty SQLite database**; the numbers you see there come from the bundled sample audit. Local `data/` is git-ignored and is never uploaded |
| **App root** | `/` — the Overview page is the default route, so `/overview` returns 404 by design (see `PROJECT_PROGRESS.md` §5.9) |

The screenshots below were captured from a local run and match the hosted layout. The deployment details,
build log and operational caveats live in [`DEPLOYMENT_STATUS.md`](DEPLOYMENT_STATUS.md).

---

## Table of contents

- [What this is (and what it is not)](#what-this-is-and-what-it-is-not)
- [Feature overview](#feature-overview)
- [Scoring model](#scoring-model)
- [Architecture](#architecture)
- [Local setup](#local-setup)
- [Running the checks](#running-the-checks)
- [Optional API keys](#optional-api-keys)
- [Data, storage and privacy](#data-storage-and-privacy)
- [Screenshots](#screenshots)
- [Deployment](#deployment)
- [Project documentation](#project-documentation)
- [Tech stack](#tech-stack)
- [License](#license)

---

## What this is (and what it is not)

**Is**

- A deterministic SEO audit engine: 31 explicit rules across 6 categories, each rule declaring its own point
  value, severity, recommendation and reference.
- A multi-page analysis workspace: audit, Core Web Vitals, keyword planning, content analysis, competitor
  comparison, backlink profiling, an assistant, a report exporter and a settings surface.
- Offline-first. Sample sites, modelled keyword demand, modelled backlink
  profiles and an offline assistant playbook all work with no keys and no internet.
- Local by default. History lives in a single SQLite file; nothing is uploaded anywhere.

**Is not**

- **Not a rank tracker.** No Google Search Console, Google Analytics or Google Ads integration is
  implemented. No ranking positions, impressions or ad data are read or stored.
- **Not a crawler.** It audits **one URL per run** (plus `robots.txt` and `/sitemap.xml` probes). There is no
  site-wide crawl, no sitemap fan-out, no JavaScript rendering.
- **Not a keyword-volume provider.** Difficulty, volume bands, CPC bands and opportunity scores are computed
  deterministically from the seed text (`source: modelled`). No third-party keyword API is bundled.
- **Not a backlink database.** Referring domains, authority score and anchor mixes are deterministic models
  derived from the domain string. The Backlink page says so on every surface.
- **Not a hosted service.** It is a Streamlit app you run yourself.

---

## Feature overview

Navigation is declared once in `app.py` with `st.navigation` — 13 pages in 5 groups.

### Audit

| Page | Route | What it does |
|---|---|---|
| **Overview** | `/overview` | Score, grade, failed-check and critical counts for the active audit; "do these three first" priority queue; audit provenance; score-history line chart; recent audits table; quick-audit form (URL + keyword, or a bundled sample). |
| **SEO Auditor** | `/auditor` | The rulebook surface: run an audit (live crawl or sample, mobile/desktop strategy, optional PageSpeed), then inspect results as **Cards** (failed checks with fix text), **Table** (all findings), **All rules** (pass/warn/fail/skip per rule) and **Page facts** (final URL, status, HTML size, title, description, H1s, canonical, robots meta, lang, viewport, images, links, word count). Exports JSON/CSV in place. |
| **Technical SEO Analyzer** | `/technical` | The technical family in isolation: the six technical checks (HTTPS, canonical, robots meta, viewport, structured data, language) worth 25 points, with a technical-weight gauge, earned-vs-available points per check, the crawler's observed signals (final URL, status, HTML size, canonical, robots meta, viewport, lang, JSON-LD and social-tag counts), robots.txt/sitemap state, and the same run-audit form as the auditor. |
| **On-Page SEO Analyzer** | `/on-page` | The on-page family in isolation: the seven on-page checks worth 25 points, a rendered SERP-snippet preview built from the crawled title and description, a field-length table against the configured title/meta targets, the heading outline, and the four `content_keyword_*` placements for the target keyword. |
| **PageSpeed & Performance** | `/pagespeed` | Core Web Vitals for the active audit (LCP, CLS, INP, FCP, TTFB, TBT) with the threshold each metric is judged against, "what to fix, in order", a re-measure control (mobile/desktop), and performance-category findings. Without an API key the numbers are the documented offline heuristic and are labelled as such. |

### Growth intelligence

| Page | Route | What it does |
|---|---|---|
| **Keyword Intelligence** | `/keywords` | Seed → prioritised plan: intent, cluster, difficulty, volume band, CPC band, opportunity score and a written rationale per keyword. Market/language/idea-count controls, intent mix pie, cluster rollup, difficulty-vs-opportunity bars, secondary keywords, CSV export, plan persistence, and a hand-off button that sends the keyword to the Content page. |
| **Content Intelligence** | `/content` | Two tabs. **Analyse draft**: word count vs the 600-word baseline, Flesch reading ease, keyword density band, title/description length checks, heading-outline issues. **Build brief**: suggested title/meta/outline/talking points/internal-link ideas, Markdown + JSON preview and Markdown download. |
| **Competitor Analysis** | `/competitors` | Scores up to a handful of public pages on the **same 100-point rubric**, then reports field average, leader, your gap to the leader, category gap table, radar comparison, side-by-side table and takeaways. Live fetch is a toggle; off means deterministic modelled snapshots. |
| **Backlink & Authority** | `/backlinks` | Builds a modelled authority profile from a domain: authority score, referring domains, total backlinks, dofollow ratio, monthly referring-domain trend, anchor-text mix, top referring domains and an outreach playbook. Saved profiles are listed. |

### Assist & deliver

| Page | Route | What it does |
|---|---|---|
| **AI SEO Assistant** | `/assistant` | Chat over the active audit. With a Gemini key, answers come from the model; without one, a built-in offline SEO playbook answers with concrete steps. "Ground the answer in the active audit" passes a trimmed finding summary as context — raw HTML is never sent. |
| **Reports** | `/reports` | Rebuilds any stored audit from its payload and exports it: **PDF** (ReportLab A4), **CSV** (UTF-8 with BOM) and **JSON**, plus "write all three to disk" into `reports/` and a payload preview. |

### Configure

| Page | Route | What it does |
|---|---|---|
| **Settings & Integrations** | `/settings` | Integration status for `GEMINI_API_KEY`, `PAGESPEED_API_KEY`, `OPENAI_API_KEY` (present/absent, source, masked value); default outbound-HTTP toggle; SQLite table counts and file size; "delete all stored data" danger zone; app/site/app-version metadata. |

### About

| Page | Route | What it does |
|---|---|---|
| **About Developer** | `/about` | Who built the app and how it is wired: the author and repository/portfolio links, the live rubric (rule count, per-category declared points vs the points actually summed from the rules) and the versions of the packages that are actually installed in the running environment, read at render time. |

---

## Scoring model

Weights are declared once in `modules/config.py` (`CATEGORY_WEIGHTS`) and imported by the auditor, the
scoring engine, the charts and the report generator, so they cannot drift apart.

| Category | Weight | Rules |
|---|---:|---:|
| Technical SEO | 25 | 6 |
| On-page | 25 | 7 |
| Content | 20 | 6 |
| Performance | 15 | 4 |
| Accessibility | 10 | 5 |
| Crawlability | 5 | 3 |
| **Total** | **100** | **31** |

- Each of the 31 rules in `modules/auditor.py` declares its own `points`; every category's rules sum exactly
  to that category's weight.
- A rule returns one of four statuses, converted to a deduction multiplier:
  `pass → 0.0`, `warn → 0.5`, `fail → 1.0`, `skip → 0.0`.
- Category score = `weight − Σ(rule points × multiplier)`, floored at 0.
- Total score = `100 × credit / measured points`, where `skip` rows are removed from **both** sides of the
  fraction. A partial audit (for example PageSpeed not collected) is therefore rescaled over what could
  actually be measured instead of being silently punished or inflated.
- Grades: **A ≥ 90**, **B ≥ 80**, **C ≥ 70**, **D ≥ 60**, **F < 60**.

Severity taxonomy: `critical` (3 rules), `high` (9), `medium` (12), `low` (7); passing checks are rendered as
`info`. The full rule-by-rule table lives in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Architecture

```
seo-intelligence-ai/
├── app.py                     # single st.set_page_config + st.navigation (5 groups, 13 pages)
├── app_pages/                 # one module per page; renders only
│   ├── home.py  auditor.py  technical.py  onpage.py  pagespeed.py
│   ├── keywords.py  content.py  competitors.py  backlinks.py
│   └── assistant.py  reports.py  settings.py  about.py
├── modules/                   # Streamlit-free business logic (unit-testable)
│   ├── config.py              # weights, thresholds, guard rails, colours, taxonomies
│   ├── models.py              # frozen dataclasses shared by every layer
│   ├── fetcher.py             # SSRF-guarded HTTP fetch (2 MB / 12 s caps)
│   ├── parser.py              # HTML → PageFacts (BeautifulSoup)
│   ├── auditor.py             # 31 rules, scoring, grading, prioritisation
│   ├── pagespeed.py           # PageSpeed Insights client + documented offline estimator
│   ├── keywords.py            # deterministic keyword planner
│   ├── content.py             # readability, density, outline checks, brief builder
│   ├── competitors.py         # live-or-modelled competitor snapshots and gap tables
│   ├── backlinks.py           # modelled authority/anchor/outreach profile
│   ├── llm.py                 # Gemini client + offline playbook + key status
│   ├── reporting.py           # JSON / CSV / PDF payload builders
│   ├── service.py             # orchestration used by pages (run_audit, dashboards)
│   └── samples.py             # three bundled offline sample sites
├── database/db.py             # thin SQLite layer (WAL, bound parameters, bounded reads)
├── ui/                        # theme.py, components.py, charts.py, state.py
├── scripts/smoke_pages.py     # headless AppTest render check for entry point + 13 pages
├── tests/                     # pytest suite: parser, 100-point scoring invariants,
│                              # fetcher/SSRF guards, report exports, PageSpeed labels
├── assets/screenshots/        # 13 page screenshots (see Screenshots)
├── .streamlit/config.toml     # dense-dashboard theme, headless server, agent API opted in
└── .github/workflows/ci.yml   # ruff + pytest + page render smoke
```

**Data flow of one audit**

```
URL / sample key
   → modules.fetcher (scheme allow-list, 2 MB cap, 12 s timeout, private/loopback hosts rejected)
   → modules.parser  (PageFacts: title, meta, headings, images, links, text metrics, JSON-LD, landmarks)
   → modules.pagespeed (PSI API when a key is present, otherwise the labelled estimator)
   → modules.auditor (31 rules → findings → category scores → 0–100 → grade)
   → modules.service.run_audit (AuditRun: audit + notices + saved id)
   → ui.state (one active run in session) + database.db (SQLite history)
   → pages render; modules.reporting renders PDF / CSV / JSON
```

**Layering rules enforced by the codebase**

- `modules/` never imports `streamlit`, so every rule, scorer and formatter is unit-testable.
- `app_pages/` never performs I/O logic; it calls `modules.service` and `ui.components`.
- `database/` never formats for display; it returns dict rows.

---

## Local setup

Requirements: **Python 3.12+** (the project targets `py312` in `pyproject.toml`).

```bash
git clone https://github.com/hamids-ai-automations/seo-intelligence-ai.git
cd seo-intelligence-ai

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt        # runtime only
# or
pip install -r requirements-dev.txt    # runtime + pytest + pytest-cov + ruff
```

Run the app:

```bash
streamlit run app.py
```

Open <http://localhost:8501>. On first load the Overview page lazily builds a **bundled sample audit**, so no
page is ever blank and nothing has to be fetched to explore the UI.

Useful runtime knobs (all optional, all read from environment variables):

| Variable | Default | Purpose |
|---|---|---|
| `SEOINTEL_DATA_DIR` | `./data` | Where the SQLite file is created. |
| `SEOINTEL_DB` | `<data dir>/seo_intelligence.db` | Explicit database path. |
| `SEOINTEL_REPORT_DIR` | `./reports` | Default target for "write all three files". |
| `SEOINTEL_GEMINI_MODEL` | `gemini-2.5-flash` | Model id used by the assistant. |

Pointing `SEOINTEL_DATA_DIR` at a temporary directory is how the test suite and the CI smoke run avoid
touching a real database.

---

## Running the checks

```bash
ruff check .                  # lint (line-length 110, E/F/I/UP/B/C4, E501 ignored)
pytest                        # unit tests
python scripts/smoke_pages.py # headless render check: app.py + all 13 pages
```

`scripts/smoke_pages.py` runs every page through Streamlit's `AppTest` harness and fails if any page raises,
so a widget misuse or a helper drift is caught before a browser sees it.

Latest local verification (2026-11-27, Python 3.12.10 in `.venv`, Streamlit 1.67.0):

| Check | Result |
|---|---|
| `ruff check .` | All checks passed |
| `pytest` | 95 passed |
| `python scripts/smoke_pages.py` | `ALL PAGES RENDER (13 pages + entrypoint)` |

---

## Optional API keys

The app runs without any key. Keys only switch on live data and model-backed answers.

| Key | Enables | Behaviour without it |
|---|---|---|
| `GEMINI_API_KEY` | Model-generated assistant answers | Answers come from the built-in offline SEO playbook, clearly labelled. |
| `PAGESPEED_API_KEY` | Measured Core Web Vitals from the PageSpeed Insights API | The documented offline estimator runs and is tagged `source="estimate"`. |
| `OPENAI_API_KEY` | Shown in Settings integration status only | Not used for any request today. |

Provide keys either as environment variables or in `.streamlit/secrets.toml` (environment wins):

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# then edit the copy — it is git-ignored
```

Keys are never written to the database, the logs or the UI (only a masked hint is shown). Resolution order
is `os.environ` → `st.secrets` → missing.

---

## Data, storage and privacy

- One SQLite file (`data/seo_intelligence.db`, WAL mode, schema version 1) with 6 tables:
  `audits`, `keyword_plans`, `content_briefs`, `competitor_snapshots`, `backlink_profiles`, `settings`.
- Every write is parameterised and every read is bounded by a limit.
- Fetcher guard rails: `http`/`https` only, private/loopback/link-local hosts rejected, 2 MB response cap,
  12 s timeout, custom user agent.
- Default outbound HTTP is **on** for audit runs; it can be turned off in Settings, and the Competitor page
  has its own per-run "allow live fetch" toggle.
- Nothing is uploaded. Reports are written to local disk only.
- `Settings → Danger zone` deletes all stored rows (`reset_demo_data`) — the SQLite file itself is kept.

`.gitignore` excludes `.streamlit/secrets.toml`, `data/`, `*.db*` and generated report files.

---

## Screenshots

Captured from the running app on Windows 10 (Chromium, viewport 1600×1000, full-page, light theme) with the
bundled sample audit loaded and no API keys configured — the state a fresh clone starts in. The six pages that
had no saved data at capture time show their designed empty states rather than mocked content.

**01 · Overview** — The default page, served at `/`. Score, grade, provenance of every number, and the priority queue.

![Overview](assets/screenshots/01-overview.png)

**02 · SEO Auditor** — All 31 rules with points, evidence and remediation across the four tabs; JSON/CSV export.

![SEO Auditor](assets/screenshots/02-auditor.png)

**03 · Technical SEO Analyzer** — The technical family in isolation: 6 checks, 25 points, plus the crawl facts the fetcher observed.

![Technical SEO Analyzer](assets/screenshots/03-technical.png)

**04 · On-Page SEO Analyzer** — The on-page family: 7 checks, 25 points, SERP preview and field lengths against configured targets.

![On-Page SEO Analyzer](assets/screenshots/04-on-page.png)

**05 · PageSpeed & Performance** — Core Web Vitals with the data-source badge; the offline estimator is labelled, never disguised as measured.

![PageSpeed & Performance](assets/screenshots/05-pagespeed.png)

**06 · Keyword Intelligence** — Cluster plan with intent, difficulty and volume — every figure tagged with provenance.

![Keyword Intelligence](assets/screenshots/06-keywords.png)

**07 · Content Intelligence** — Draft analysis and brief builder. Empty state shown: no draft was analysed in this session.

![Content Intelligence](assets/screenshots/07-content.png)

**08 · Competitor Analysis** — The same rubric applied to competing domains. Empty state shown: no competitors scored yet.

![Competitor Analysis](assets/screenshots/08-competitors.png)

**09 · Backlink & Authority** — Modelled authority profile, with every value labelled as modelled.

![Backlink & Authority](assets/screenshots/09-backlinks.png)

**10 · AI SEO Assistant** — Grounded chat; without a key it answers from the offline knowledge base.

![AI SEO Assistant](assets/screenshots/10-assistant.png)

**11 · Reports** — Rebuild a saved audit into PDF/CSV/JSON without re-fetching the site.

![Reports](assets/screenshots/11-reports.png)

**12 · Settings & Integrations** — Key status, network default, database statistics and the guarded reset.

![Settings & Integrations](assets/screenshots/12-settings.png)

**13 · About Developer** — Author, stack, and the live rubric read from the rule registry.

![About Developer](assets/screenshots/13-about.png)

All 13 files live in `assets/screenshots/` and are referenced with relative paths, so they render on GitHub and
in any local Markdown viewer.

## Deployment

### Streamlit Community Cloud — already deployed

Live instance: **<https://hamid-seo-intelligence-ai.streamlit.app/>**

| Setting | Value |
|---|---|
| Repository / branch | `hamids-ai-automations/seo-intelligence-ai` · `main` |
| Main file path | `app.py` |
| Runtime provisioned by the platform | Python 3.14.10 · streamlit 1.67.0 |
| Secrets | none — the app runs on the bundled sample audit |

Pushes to `main` rebuild the app automatically. To stand up a second instance, choose **New app → From existing
repo**, set **Main file path** to `app.py`, and add keys under **App settings → Secrets** if you want live data:

```toml
GEMINI_API_KEY = "..."
PAGESPEED_API_KEY = "..."
```

These map 1:1 to the environment variable names the code reads. Without them the app starts on the bundled
sample audit and is fully demonstrable.

### Any container / VM

```bash
pip install -r requirements.txt
streamlit run app.py --server.port 8501 --server.headless true
```

### Deployment notes

- `.streamlit/config.toml` sets `server.headless = true` and `enableAgentApi = true`. The agent API exposes a
  callable surface at `/_stcore/agent/mcp` (and `/_stcore/agent/openapi.json`) — useful for automation, but
  for a **public** deployment consider turning `enableAgentApi` off unless you need it.
- `browser.gatherUsageStats = false`, so no Streamlit telemetry is sent.
- The SQLite file is local to the instance. On ephemeral hosting (Community Cloud, most containers) history
  resets on redeploy; mount a persistent volume or set `SEOINTEL_DATA_DIR` to one if history matters.
- The hosted instance starts on an **empty database**: schema is created on first connect and the Overview then
  builds the bundled sample audit. Nothing from a local `data/` directory is ever uploaded (it is git-ignored).
- Current deployment readiness and known gaps: see [DEPLOYMENT_STATUS.md](DEPLOYMENT_STATUS.md).

---

## Project documentation

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layer-by-layer design, full 31-rule table, data model, extension guides. |
| [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md) | Implementation status per page/module, verification evidence, known gaps. |
| [PROJECT_CHANGELOG.md](PROJECT_CHANGELOG.md) | Version history. |
| [DEPLOYMENT_STATUS.md](DEPLOYMENT_STATUS.md) | Deployment readiness checklist, environment matrix, verification log. |

---

## Tech stack

| Layer | Choice |
|---|---|
| UI | Streamlit 1.67 (`st.navigation`, `st.Page`), theme tokens in `.streamlit/config.toml` |
| Charts | Apache ECharts specs via `st.echarts_chart`; `ui/charts.py` returns plain dicts, so no plotting dependency ships |
| HTML parsing | BeautifulSoup 4 |
| HTTP | requests 2.3x |
| Models | frozen dataclasses (`modules/models.py`); no ORM, no Pydantic in the request path |
| Reports | ReportLab 5 (A4 PDF, imported lazily inside `modules/reporting.py`) |
| Storage | SQLite via stdlib `sqlite3` |
| Quality | ruff, pytest, Streamlit `AppTest` render smoke |

---

## License

MIT — see [LICENSE](LICENSE). © 2026 Muhammad Hamid.
*（内容由AI生成，仅供参考）*
