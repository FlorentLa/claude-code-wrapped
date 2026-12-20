#!/usr/bin/env python3
"""Screenshot every slide of a rendered page in a phone-shaped window (540 x 960 at 2x = 1080 x 1920).

Usage: uv run --with playwright spikes/video-export/phone_screens.py <page.html> <folder for the PNGs>
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

page_file, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 540, "height": 960}, device_scale_factor=2)
    page.goto(page_file.as_uri())
    ids = page.eval_on_selector_all("main section", "els => els.map(e => e.id)")
    for n, key in enumerate(ids, 1):
        page.goto(f"{page_file.as_uri()}#{n}")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(out / f"{n:02d}-{key}.png"))
    print(len(ids), "slides:", " ".join(ids))
    browser.close()
