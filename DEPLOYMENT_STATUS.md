# DEPLOYMENT STATUS — SEO Intelligence AI

**Version:** 1.2.0 · **Assessed:** 2026-11-27 · **Assessor:** local automated verification plus the GitHub Actions run

Verdict up front: **published and CI-green on GitHub; still not hosted anywhere.** The source is public at
<https://github.com/hamids-ai-automations/seo-intelligence-ai> (first commit `0cc3aaa`) and the `CI` workflow
runs lint → pytest → headless render gate on every push. What remains is only the hosted instance: Streamlit
Community Cloud deployment has **not** been performed because it requires an interactive GitHub OAuth login
that cannot be completed unattended. Nothing here should be read as "live".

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
| CI pipeline | ✅ Green | `.github/workflows/ci.yml` runs on push: `ruff check`, `pytest` (95), `scripts/smoke_pages.py` (13 pages), secrets guard |
| Git repository / remote | ✅ Published | `github.com/hamids-ai-automations/seo-intelligence-ai`, branch published, first commit `0cc3aaa` |
| Screenshots for the README | ✅ Captured | 13 full-page PNGs (`01-overview.png` … `13-about.png`, 3.39 MB total) in `assets/screenshots/`; still untracked in the working tree — commit pending |
| Hosted deployment (Community Cloud / VM) | ❌ Pending | No hosted instance exists. Community Cloud needs an interactive GitHub OAuth login, which blocks unattended runs; self-hosting is unstarted |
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
| 9 | Git repository initialised and pushed | ✅ public repo, CI green |
| 10 | Screenshots captured | ✅ 13 PNGs in `assets/screenshots/` (commit still pending) |

---

## 4. Publication state

```
$ git log --oneline -1
0cc3aaa feat: initial commit - SEO Intelligence AI

$ git remote -v
origin  https://github.com/hamids-ai-automations/seo-intelligence-ai.git (fetch)
origin  https://github.com/hamids-ai-automations/seo-intelligence-ai.git (push)
```

GitHub Actions (`CI`, Python 3.12) runs on push and is green: `ruff check` → `pytest` (95 passed) →
`scripts/smoke_pages.py` (`ALL PAGES RENDER (13 pages + entrypoint)`) → secrets-committed guard.
No `data/` directory is produced inside the checkout during CI.

Known routing quirk (tracked in PROJECT_PROGRESS.md §5.9): the Overview page is registered with
`default=True`, so Streamlit serves it at `/` and ignores its `url_path="overview"`; `GET /overview` returns
404. Use `/` for the app root.

---

## 4b. Verification log (2026-11-27)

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

0. Done already: the repository is published (`0cc3aaa`) and `CI` is green. Only the pending
   `assets/screenshots/` commit is outstanding.
1. Community Cloud → **New app** → **From existing repo** → `hamids-ai-automations/seo-intelligence-ai`,
   default branch, **Main file path** `app.py`, Python **3.12** (the console step needs an interactive
   GitHub OAuth login — that is the current blocker).
2. Optional: **App settings → Secrets** add `GEMINI_API_KEY` / `PAGESPEED_API_KEY` (same names as the env vars).
3. Deploy and open the app; the Overview page renders at `/` with a bundled sample audit and no keys set.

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
curl -s -o /dev/null -w "%{http_code}\n" https://<host>/               # expected: 200 (Overview is the default page)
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

Done: source published (`0cc3aaa`), CI green, screenshots captured, README screenshots embedded.

Remaining — in order:

1. `git add assets/screenshots && git commit && git push` so the README images resolve on GitHub.
2. Create the Streamlit Community Cloud app (needs the interactive GitHub OAuth login): repo
   `hamids-ai-automations/seo-intelligence-ai`, branch, main file `app.py`, Python 3.12.
3. Optional: add `GEMINI_API_KEY` / `PAGESPEED_API_KEY` under **App settings → Secrets**.
4. Verify on the hosted URL: `/_stcore/health` → `ok`, `/` → 200, then the click-through in §5.3.
5. Record the live URL here and in the README, and flip the "hosted deployment" row above to ✅.

Until steps 1–5 are done, this project is **published but not deployed**.
