"""Headless render check for every page using Streamlit's AppTest harness.

Run with the project interpreter:
    python scripts/smoke_pages.py

Each page module is executed in-process against a real ScriptRunner, so a page
that raises, misuses a widget, or drifts from the shared helpers fails here
before it can fail in a browser.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

ENTRYPOINT = "app.py"
PAGES = [
    "app_pages/home.py",
    "app_pages/auditor.py",
    "app_pages/technical.py",
    "app_pages/onpage.py",
    "app_pages/pagespeed.py",
    "app_pages/keywords.py",
    "app_pages/content.py",
    "app_pages/competitors.py",
    "app_pages/backlinks.py",
    "app_pages/assistant.py",
    "app_pages/reports.py",
    "app_pages/settings.py",
    "app_pages/about.py",
]
TIMEOUT = 120


def run_page(path: str) -> AppTest:
    app = AppTest.from_file(str(ROOT / path), default_timeout=TIMEOUT)
    app.run()
    return app


def main() -> int:
    failures: list[str] = []

    for path in [ENTRYPOINT, *PAGES]:
        try:
            app = run_page(path)
        except Exception as exc:  # noqa: BLE001 - report every page, not just the first failure
            failures.append(f"{path}: {exc.__class__.__name__}: {exc}")
            print(f"FAIL {path} -> {exc.__class__.__name__}: {exc}")
            continue

        if app.exception:
            detail = "; ".join(str(e.value) for e in app.exception)
            failures.append(f"{path}: {detail}")
            print(f"FAIL {path} -> {detail}")
            continue

        widgets = len(app.markdown) + len(app.button) + len(app.metric)
        print(f"OK   {path} -> {widgets} rendered elements")

    if failures:
        print(f"\n{len(failures)} page(s) failed")
        return 1

    print(f"\nALL PAGES RENDER ({len(PAGES)} pages + entrypoint)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
