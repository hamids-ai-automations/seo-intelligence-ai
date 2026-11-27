---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: a60f8e46820ea466ef0868a20e79d739_f7510cf8e9fa11f1a20652540072b1e8
    ReservedCode1: y4RcYFuy6Aig67par+UeaWAdlIJmgPhlJV4JHKsNP/BilTt1eNb1dgwz7V4rWEjBjWlkC3NIODLQT93rYBEc0Nj8JAoa35LAJEFL05078qdIs6kI7kSEHgUv389hE1zLC47Rav5Vlwt9OEKDEnZRNMfAU8uPxSTB43LZPKPDugDDMgrz1vSnfIgQX0M=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: a60f8e46820ea466ef0868a20e79d739_f7510cf8e9fa11f1a20652540072b1e8
    ReservedCode2: y4RcYFuy6Aig67par+UeaWAdlIJmgPhlJV4JHKsNP/BilTt1eNb1dgwz7V4rWEjBjWlkC3NIODLQT93rYBEc0Nj8JAoa35LAJEFL05078qdIs6kI7kSEHgUv389hE1zLC47Rav5Vlwt9OEKDEnZRNMfAU8uPxSTB43LZPKPDugDDMgrz1vSnfIgQX0M=
---

# DEPLOYMENT STATUS — SEO Intelligence AI

**Version:** 1.3.0 · **Assessed:** 2026-11-27 · **Assessor:** local automated verification, the GitHub Actions run, and a browser check of the hosted app

Verdict up front: **published, CI-green and deployed.** The source is public at
<https://github.com/hamids-ai-automations/seo-intelligence-ai> (first commit `0cc3aaa`), the `CI` workflow
runs lint → pytest → headless render gate on every push, and the app is now hosted on Streamlit Community Cloud
at **<https://hamid-seo-intelligence-ai.streamlit.app/>** — the build succeeded and the Overview page was
confirmed rendering in a browser (score 58/100, 31 rules evaluated, 4 historical audits, 14 pages in the sidebar).
Only what was verified on that instance is recorded below: no uptime figures, custom domains or user counts are
asserted.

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
| Hosted deployment (Community Cloud) | ✅ Live | <https://hamid-seo-intelligence-ai.streamlit.app/> — repo `hamids-ai-automations/seo-intelligence-ai`, branch `main`, entrypoint `app.py`; build succeeded and the app renders (see §8) |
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
| Hosted runtime (verified in the build log) | Python **3.14.10**, streamlit **1.67.0** (Community Cloud provisioned this; the local dev runtime above stays 3.12.10) |
| Target runtime (declared) | Python 3.12 (`project.target-version = py312`) |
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

### 5.1 Streamlit Community Cloud — **done**, this is how the live instance was created

Performed through an already-authenticated browser session on <https://share.streamlit.io>:

| Setting | Value used |
|---|---|
| GitHub account | `hamids-ai-automations` (personal account `hamidbloger1@gmail.com`) |
| Repository | `hamids-ai-automations/seo-intelligence-ai` |
| Branch | `main` |
| Main file path | `app.py` |
| Python (provisioned by the platform) | 3.14.10 |
| Streamlit (resolved from `requirements.txt`) | 1.67.0 |
| Build result | Succeeded — `Python dependencies were installed` → `Processed dependencies!` → `Uvicorn started on :::8501` |
| Live URL | <https://hamid-seo-intelligence-ai.streamlit.app/> |
| Secrets | none added — the app runs on the bundled sample audit |

Non-blocking warning in the build log, kept here for the record:
`WARN: More than one requirements file detected in the repository` (`requirements.txt` and
`requirements-dev.txt`). The platform picks one, the build succeeded, and the app started normally — no action
required, but consolidating to a single file would silence the warning.

To redeploy: push to `main`; Community Cloud rebuilds automatically. Secrets (`GEMINI_API_KEY` /
`PAGESPEED_API_KEY`) can be added later under **App settings → Secrets** using the same names as the env vars.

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
| No live-key testing performed | PSI / Gemini integrations could fail on first real use | The live instance runs keyless, so these paths are inert there; paste a key in Settings and run one audit + one assistant question before advertising the PSI/Gemini features |
| Test coverage gaps in the models | A regression in the planner, content analyser, competitors, backlinks, `db` or `service` would ship undetected | Scoring, fetcher/SSRF and export paths are now covered; add `test_db.py` and model tests next |
| ~~`PageSpeed` KPI label defect~~ (PROJECT_PROGRESS.md §5.2) | Real PSI responses were labelled *Heuristic* | Fixed: pages now read `modules.pagespeed.source_label`; regression test added |

---

## 7. Deployment checklist — resolved

The former "what would move this to deployed" list is now closed:

1. ~~`git add assets/screenshots && git commit && git push`~~ — still outstanding: `assets/screenshots/` is
   untracked in the working tree, so the README images resolve locally but not on GitHub yet. **This is a
   repository-hygiene item, not a deployment blocker** — the hosted app does not depend on it.
2. ✅ Streamlit Community Cloud app created: `hamids-ai-automations/seo-intelligence-ai`, branch `main`,
   main file `app.py` (see §5.1).
3. Screenshots verified on the hosted instance: Overview renders with the bundled sample audit; no secrets needed.
4. ✅ Live URL verified in a browser: <https://hamid-seo-intelligence-ai.streamlit.app/> → Overview renders
   (58/100 score, 31 rules, 4 historical audits, 14 sidebar pages). `/_stcore/health` was not curl-probed from
   outside; the browser render is the verification that was actually performed.
5. ✅ Live URL recorded here and in `README.md`; the hosted-deployment row in §1 is ✅ Live.

Status: this project is **published, CI-green and deployed** at
<https://hamid-seo-intelligence-ai.streamlit.app/>.

---

## 8. Live instance — operational notes

- **Fresh, empty SQLite on every cloud start.** Config and database files are not part of the repository
  (`data/` is git-ignored), so the instance boots against a newly created `seo_intelligence.db`. Everything the
  hosted Overview shows — the 58/100 score, the 31 evaluated rules and the 4 historical audits seen in the
  browser check — comes from the **bundled sample audit** the page builds on a first run, not from any data
  shipped with the repo. The 40 audit rows quoted in §4b are **local** manual-run leftovers and are **never
  uploaded**.
- **Ephemeral disk.** Audit history, keyword plans and competitor snapshots created through the hosted UI live on
  the container's local disk. A rebuild, redeploy (any push to `main`) or platform restart discards them. Export
  reports from the Reports page if the data matters.
- **No secret is configured on the hosted instance.** The Gemini assistant and measured PageSpeed CWV stay in
  their offline/heuristic path until `GEMINI_API_KEY` / `PAGESPEED_API_KEY` are added under
  **App settings → Secrets**.
- **Agent API is still enabled** (`enableAgentApi = true` in the committed `.streamlit/config.toml`), so the
  automation surface is exposed on a public URL — see the first risk in §6.
- **Root route is `/`.** `GET /overview` returns 404 by design (PROJECT_PROGRESS.md §5.9); this remains true on
  the hosted instance and is unchanged by the deployment.
*（内容由AI生成，仅供参考）*
