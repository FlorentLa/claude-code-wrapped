#!/usr/bin/env python3
"""Drive a rendered page in Chrome and check what only a browser can show: moving between slides
by key, wheel and swipe, the guess, Play and Pause, music on and off, and the card saved as a PNG.

Usage: uv run --with playwright scripts/check_page_in_chrome.py <page.html> <folder for the PNG>
Exits 1 when a check fails.
"""
import struct
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

# Records every AudioContext the page makes, so its state can be read from outside.
WATCH_AUDIO = """
(() => {
  const Real = window.AudioContext || window.webkitAudioContext;
  if (!Real) return;
  window.__audio = [];
  window.AudioContext = class extends Real { constructor(...a) { super(...a); window.__audio.push(this); } };
})();
"""
SWIPE = """
(dy) => {
  const touch = (y) => new Touch({ identifier: 1, target: document.body, clientX: 200, clientY: y });
  window.dispatchEvent(new TouchEvent("touchstart", { touches: [touch(600)], changedTouches: [touch(600)] }));
  window.dispatchEvent(new TouchEvent("touchend", { touches: [], changedTouches: [touch(600 - dy)] }));
}
"""


def main():
    page_file, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    failures, problems = [], []

    def check(name, got, want):
        ok = got == want
        print("%-4s %s%s" % ("ok" if ok else "FAIL", name, "" if ok else ": got %r, want %r" % (got, want)))
        if not ok:
            failures.append(name)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True,
                                    args=["--autoplay-policy=no-user-gesture-required"])
        context = browser.new_context(viewport={"width": 1440, "height": 900}, has_touch=True, accept_downloads=True)
        context.add_init_script(WATCH_AUDIO)
        page = context.new_page()
        page.on("pageerror", lambda error: problems.append(str(error)))
        page.on("console", lambda message: problems.append(message.text) if message.type == "error" else None)
        page.clock.install()
        page.goto(page_file.as_uri())

        def shown():
            return page.evaluate("Array.from(document.querySelectorAll('main section')).filter(s => !s.hidden).map(s => s.id)")
        ids = page.evaluate("Array.from(document.querySelectorAll('main section')).map(s => s.id)")
        check("opens on the cover alone", shown(), [ids[0]])
        page.keyboard.press("ArrowRight")
        check("right arrow moves on", shown(), [ids[1]])
        page.keyboard.press("PageDown")
        check("page down moves on", shown(), [ids[2]])
        page.keyboard.press("ArrowLeft")
        check("left arrow moves back", shown(), [ids[1]])
        page.clock.fast_forward(400)
        page.mouse.wheel(0, 120)
        check("wheel moves on", shown(), [ids[2]])
        page.evaluate(SWIPE, 120)
        check("swipe up moves on", shown(), [ids[3]])
        page.evaluate(SWIPE, -120)
        check("swipe down moves back", shown(), [ids[2]])

        page.goto(page_file.as_uri() + "#%d" % (ids.index("guess") + 1))
        page.reload()
        check("an address opens its slide alone", shown(), ["guess"])
        total = page.get_attribute(".guess-choices", "data-total")
        check("the total is not on the slide before a guess", total in page.inner_text("#guess"), False)
        answers = []
        for button in page.query_selector_all("#guess .choice"):
            button.click()
            answers.append(page.inner_text("#guess .answer").split(".")[0])
        check("each guess is answered, one of them right", sorted(answers), ["Higher", "Lower", "Right"][:len(set(answers))])
        check("the total shows after a guess", total in page.inner_text("#guess"), True)

        at = shown()[0]
        page.click("#play")
        page.clock.fast_forward(9000)
        check("Play moves to the next slide on its timer", shown(), [ids[ids.index(at) + 1]])
        page.click("#play")
        page.clock.fast_forward(20000)
        check("Pause holds the slide", shown(), [ids[ids.index(at) + 1]])

        page.click("#sound")
        page.wait_for_function("document.getElementById('sound').getAttribute('aria-pressed') === 'true'")
        check("music runs once turned on", page.evaluate("window.__audio.map(a => a.state)"), ["running"])
        page.click("#sound")
        page.clock.fast_forward(500)
        page.wait_for_function("window.__audio[0].state === 'closed'")
        check("music stops once turned off", page.evaluate("window.__audio.map(a => a.state)"), ["closed"])

        page.goto(page_file.as_uri() + "#%d" % (ids.index("card") + 1))
        page.reload()
        with page.expect_download() as download:
            page.click("#download")
        saved = out / "card.png"
        download.value.save_as(str(saved))
        data = saved.read_bytes()
        check("the card is saved as a PNG of 1200 by 630", (data[:8] == b"\x89PNG\r\n\x1a\n", struct.unpack(">II", data[16:24])),
              (True, (1200, 630)))
        pictures = page.evaluate("document.querySelectorAll('#share-art image').length")
        colours = page.evaluate("""async () => {
            const img = new Image(); img.src = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(
                document.querySelector('#share-art svg'))], {type: 'image/svg+xml'}));
            await img.decode();
            const c = document.createElement('canvas'); c.width = 1200; c.height = 630;
            const g = c.getContext('2d'); g.drawImage(img, 0, 0);
            const seen = new Set(); const d = g.getImageData(0, 0, 1200, 630).data;
            for (let i = 0; i < d.length; i += 4 * 97) seen.add(d[i] >> 5 << 6 | d[i + 1] >> 5 << 3 | d[i + 2] >> 5);
            return seen.size; }""")
        print("     card pictures: %d, distinct colours sampled: %d, PNG: %s (%d bytes)" % (pictures, colours, saved, len(data)))
        check("the card is not a blank rectangle", colours > 3, True)
        browser.close()
    check("no script error and no console error", problems, [])
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
