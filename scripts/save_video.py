#!/usr/bin/env python3
"""Press "Save the video" on a rendered page and keep the file the browser makes.

Usage: uv run --with playwright scripts/save_video.py <page.html> <video.mp4> [chrome|firefox|webkit]
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

page_file, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
name = sys.argv[3] if len(sys.argv) > 3 else "chrome"
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome") if name == "chrome" else getattr(p, name).launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
    problems = []
    page.on("pageerror", lambda error: problems.append(str(error)))
    page.goto(page_file.as_uri())
    slides = page.eval_on_selector_all("main section", "els => els.map(e => e.id)")
    page.goto(f"{page_file.as_uri()}#{slides.index('card') + 1}")
    with page.expect_download(timeout=180000) as download:
        page.click("#video")
    download.value.save_as(str(out))
    print(name, browser.version, "|", page.inner_text("#video-status"), "|", out.stat().st_size, "bytes", "|", problems or "no script error")
    browser.close()
