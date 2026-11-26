# DEPLOYMENT STATUS — SEO Intelligence AI

**Version:** 1.1.0 · **Assessed:** 2026-11-27 · **Assessor:** local automated verification on the development machine

Verdict up front: **runnable and demonstrable locally; not yet published anywhere.** The application starts,
serves every route and passes lint/test/render gates on the local machine. It is blocked from being *deployed*
only by repository hygiene items (no Git history, no captured screenshots), not by application defects.

---

## 1. Status board

| Dimension | Status | Detail |
|---|---|---|
| Local run (HTTP) | ✅ Ready | `streamlit run app.py` served on port 8599; `/_stcore/health` → `200 ok` |
| All routes reachable | ✅ Ready | 13/13 routes returned HTTP 200 (see §4) |
| Headless page render gate | ✅ Ready | `scripts/smoke_pages.py` → `ALL PAGES RENDER (13 pages + entrypoint)` |
| Lint | ✅ Ready | `ruff check .` → all checks passed |
| Unit tests | ✅ Expanded | 95 passed: parser, 100-point scoring invariants, fetcher/SSRF guards, report exports, PageSpeed labels; `db`/`service` still untested |
| Offline demo (no keys, no network) | ✅ Ready | Bundled sample audit auto-loads on Overview |
| Optional live data (Gemini / PageSpeed) | ✅ Ready, unverified live | Code paths exist; no live key present on this machine, so `psi` and model calls were not exercised |
| Secrets handling | ✅ Ready | `.streamlit/secrets.toml` git-ignored; template added; keys never persisted or logged |
| CI pipeline definition | ✅ Ready (unexecuted) | `.github/workflows/ci.yml` added; cannot run until a Git remote exists |
| Git repository / remote | ❌ Blocking | No `.git` directory → nothing committed, no push target, CI cannot trigger |
| Screenshots for the README | ❌ Gap | `assets/screenshots/` empty |
| Hosted deployment (Community Cloud / VM) | ❌ Not attempted | No hosted instance exists |
| Persistent storage in hosting | ⚠️ Design note | SQLite lives on the instance's local disk; ephemeral hosts lose history on redeploy |

---

## 2. Environment matrix

| Item | Value |
|---|---|
| OS (verified) | Windows 10 Pro 19045 |
| Python (verified) | 3.12.10 |
| Streamlit (verified) | 1.67.0 |
| Requirement floor | `streamlit>=1.67,<2`, `pandas>=3.0,<4`, `numpy>=2.3,<3`, `altair>=6.0,<7`, `beautifulsoup4>=4.13,<5`, `requests>=2.32,<3`, `pydantic>=2.9,<3`, `reportlab>=5.0,<6` |
| Dev extra | `pytest>=8.0`, `pytest-cov>=5.0`, `ruff>=0.6` |
| Target runtime for hosting | Python 3.12 (`project.target-version = py312`) |
| Declared-but-unused dependencies | `pandas`, `numpy`, `altair`, `pydantic` (see PROJECT_PROGRESS.md §5.7) |

### Runtime configuration in effect

`.streamlit/config.toml`:

- `[server] headless = true`, `enableAgentApi = true`, `agentWaitTimeout = 60`
- `[browser] gatherUsageStats = false` (no Streamlit telemetry)
- Theme: dense-dashboard token set, explicit light + dark palettes, Inter / JetBrains Mono

### Environment variables

| Variable | Required? | Default | Effect |
|---|---|---|---|
| `GEMINI_API_KEY` | No | — | Model-backed assistant answers |
| `PAGESPEED_API_KEY` | No | — | Measured Core Web Vitals (`source="psi"`) |
| `OPENAI_API_KEY` | No | — | Status display only; no request uses it |
| `SEOINTEL_DATA_DIR` | No | `./data` | SQLite location |
| `SEOINTEL_DB` | No | `<data dir>/seo_intelligence.db` | Explicit DB path |
| `SEOINTEL_REPORT_DIR` | No | `./reports` | Default report output directory |
| `SEOINTEL_GEMINI_MODEL` | No | `gemini-2.5-flash` | Assistant model id |

---

## 3. Pre-deployment checklist

| # | Item | State |
|---|---|---|
| 1 | `app.py` at repository root | ✅ |
| 2 | `requirements.txt` installable on Python 3.12 | ✅ verified in a project-local `.venv` (Python 3.12.10) |
| 3 | No secrets committed | ✅ `secrets.toml` git-ignored; CI asserts it |
| 4 | Fresh clone starts empty and still shows content | ✅ Overview lazily builds a bundled sample audit |
| 5 | SQLite directory auto-created | ✅ `database/db.py` creates parent dirs on connect |
| 6 | Report directory auto-created on write | ✅ `modules/reporting.write_report_files` creates it |
| 7 | Telemetry disabled | ✅ |
| 8 | Agent API decision for public hosting | ⚠️ currently **enabled** — turn off if not needed |
| 9 | Git repository initialised and pushed | ❌ blocking |
| 10 | Screenshots captured | ❌ gap (cosmetic for deployment, visible in README) |

---

## 4. Verification log (2026-11-27)

```
$ ruff check .
All checks passed

$ pytest
95 passed

$ python scripts/smoke_pages.py
ALL PAGES RENDER (13 pages + entrypoint)

$ streamlit run app.py --server.port 8599 --server.headless true   (local probe, then stopped)
/_stcore/health      -> 200 ok
/overview            -> 200
/auditor             -> 200
/technical           -> 200
/on-page             -> 200
/pagespeed           -> 200
/keywords            -> 200
/content             -> 200
/competitors         -> 200
/backlinks           -> 200
/assistant           -> 200
/reports             -> 200
/settings            -> 200
/about               -> 200
```

Database after the probe: `audits=40, keyword_plans=0, content_briefs=0, competitor_snapshots=0,
backlink_profiles=0`, 600 KB, `schema_version=1`. These rows are local manual-run leftovers; `data/` is
git-ignored and is not part of the deliverable.

---

## 5. Deployment runbook

### 5.1 Streamlit Community Cloud (recommended for a public demo)

1. `git init && git add -A && git commit -m "SEO Intelligence AI 1.1.0"` in the project directory.
2. Add the remote (`https://github.com/hamids-ai-automations/seo-intelligence-ai`) and push the default branch.
3. Confirm the `CI` workflow runs green (lint → pytest → render smoke).
4. Community Cloud → **New app** → pick the repo/branch → **Main file path** `app.py` → Python **3.12**.
5. Optional: **App settings → Secrets** add `GEMINI_API_KEY` / `PAGESPEED_API_KEY` (same names as the env vars).
6. Deploy and open the app; the Overview page should render a sample audit with no keys set.

### 5.2 Self-hosted (VM / container)

```bash
pip install -r requirements.txt
streamlit run app.py --server.port 8501 --server.headless true
```

Put a reverse proxy in front for TLS. Mount a persistent volume and point `SEOINTEL_DATA_DIR` at it if audit
history must survive restarts.

### 5.3 Post-deploy smoke (any target)

```bash
curl -fsS https://<host>/_stcore/health        # expect: ok
curl -s -o /dev/null -w "%{http_code}\n" https://<host>/overview
```

Then click through: Overview → SEO Auditor (run a bundled sample) → PageSpeed → Reports (export PDF) →
Settings (integration status). These five steps cover every layer including SQLite and ReportLab.

---

## 6. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Agent API enabled (`enableAgentApi = true`) on a public instance | Automation surface exposed beyond the UI | Set `enableAgentApi = false` in `.streamlit/config.toml` for public deployments unless intentionally used |
| Ephemeral disk on Community Cloud | Audit history silently resets on redeploy | Document it (done in README); mount a volume or export reports for retention |
| No live-key testing performed | PSI / Gemini integrations could fail on first real use | Paste a key in Settings and run one audit + one assistant question before announcing the deployment |
| Test coverage gaps in the models | A regression in the planner, content analyser, competitors, backlinks, `db` or `service` would ship undetected | Scoring, fetcher/SSRF and export paths are now covered; add `test_db.py` and model tests next |
| ~~`PageSpeed` KPI label defect~~ (PROJECT_PROGRESS.md §5.2) | Real PSI responses were labelled *Heuristic* | Fixed: pages now read `modules.pagespeed.source_label`; regression test added |

---

## 7. What would move this to "deployed"

1. `git init` + first commit + push to `REPO_URL`.
2. Green CI run.
3. Community Cloud (or VM) instance created and reachable.
4. Health endpoint and the five-step click-through verified on the hosted URL.
5. Screenshots captured and committed (README placeholders replaced).
6. Record the live URL in this file and in the README.
