#!/usr/bin/env python3
"""Run spike.js on a rendered page in Chrome, Firefox and WebKit, and keep the MP4 each one makes.

Usage: uv run --with playwright spikes/video-export/run_spike.py <page.html> <folder for the results>
The page is opened from disk in a desktop-sized window, as a person would open it.
"""
import base64
import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
SLIDES = [["cover", 2.5], ["numbers", 4.5], ["rhythm", 4], ["clock", 4.5], ["actions", 4],
          ["tokens", 4], ["shipped", 4], ["title", 5], ["line", 4], ["closing", 3]]
page_file, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
source = (HERE / "mp4.js").read_text() + (HERE / "spike.js").read_text()

with sync_playwright() as p:
    for name, launch in (("chrome", lambda: p.chromium.launch(channel="chrome")),
                         ("firefox", p.firefox.launch), ("webkit", p.webkit.launch)):
        try:
            browser = launch()
        except Exception as error:
            print(name, "did not start:", str(error).splitlines()[0])
            continue
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(page_file.as_uri())
        try:
            result = page.evaluate(f"(() => {{ {source}; return spike({json.dumps({'slides': SLIDES})}); }})()")
        except Exception as error:
            result = {"seen": {"crashed": str(error).splitlines()[0]}}
        print(name, browser.version, json.dumps(result["seen"]))
        if result.get("base64"):
            video = out / f"{name}.mp4"
            video.write_bytes(base64.b64decode(result["base64"]))
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                 "stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,nb_read_frames,has_b_frames:format=duration,size",
                 "-of", "json", str(video)], capture_output=True, text=True)
            print(name, "ffprobe:", " ".join(probe.stdout.split()), probe.stderr.strip())
        browser.close()
