# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf==1.24.14"]
# ///
"""
make_pdf.py — turns a day's report.html into report.pdf and checks it.

Usage:  uv run tools/make_pdf.py days/<folder>

It prints the page with headless Chrome or Chromium, then fails unless the PDF has exactly two pages
and every equation rendered. It also saves preview-1.png and preview-2.png (ignored by git), so the layout can be looked at.
Set CHROME=/path/to/chrome if the browser isn't found.
"""

import glob
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import fitz  # PyMuPDF

EXPECTED_PAGES = 2
BROWSER_NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "chrome-headless-shell"]
BROWSER_PATHS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    # Where Playwright keeps its browsers
    "~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome",
    "~/.cache/ms-playwright/chromium_headless_shell-*/chrome-*/*headless*shell",
    "/opt/pw-browsers/chromium-*/chrome-linux*/chrome",
    "/opt/pw-browsers/chromium_headless_shell-*/chrome-*/*headless*shell",
]


def find_browser() -> str:
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    for name in BROWSER_NAMES:
        if shutil.which(name):
            return shutil.which(name)
    for pattern in BROWSER_PATHS:
        matches = sorted(glob.glob(os.path.expanduser(pattern)))
        if matches:
            return matches[-1]
    sys.exit("No Chrome or Chromium found. Install one, or set CHROME=/path/to/chrome.")


def print_to_pdf(browser: str, report: Path, pdf: Path) -> None:
    pdf.unlink(missing_ok=True)  # so an old PDF can't pass for a new one
    # A profile of its own: an already open Chrome would otherwise take over the job.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        command = [browser, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                   f"--print-to-pdf={pdf}", report.as_uri()]
        if sys.platform.startswith("linux"):
            command.insert(1, "--no-sandbox")  # needed when running as root in a container
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    if not pdf.exists():
        sys.exit(f"The browser made no PDF:\n{result.stderr[-2000:]}")


def check_and_preview(pdf: Path) -> list[str]:
    problems = []
    with fitz.open(pdf) as document:
        if len(document) != EXPECTED_PAGES:
            problems.append(f"{len(document)} pages, not {EXPECTED_PAGES}: shorten the text or shrink a figure")
        for old_preview in pdf.parent.glob("preview-*.png"):
            old_preview.unlink()
        for number, page in enumerate(document, start=1):
            page.get_pixmap(dpi=110).save(pdf.parent / f"preview-{number}.png")
            text = page.get_text()
            if "$$" in text or "\\(" in text:
                problems.append(f"page {number} has an equation that didn't render")
    return problems


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1]).resolve()
    report, pdf = folder / "report.html", folder / "report.pdf"
    if not report.exists():
        sys.exit(f"{report} not found. Copy templates/report.html there first.")
    print_to_pdf(find_browser(), report, pdf)
    problems = check_and_preview(pdf)
    if problems:
        sys.exit("NOT READY: " + "; ".join(problems))
    print(f"OK: {pdf} ({pdf.stat().st_size // 1024} KB, {EXPECTED_PAGES} pages). Now look at preview-1.png and preview-2.png.")


if __name__ == "__main__":
    main()
