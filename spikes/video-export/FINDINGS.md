# Video export

Whether the page can turn its own slides into a video for a phone screen, inside the browser, as
one self-contained file opened from disk. Run on the invented sample
(`scripts/preview_page.py tests/fixtures/summary-sample.json <folder>`), in Chrome 159, Firefox 162
and WebKit 27.2 on macOS, through Playwright (`run_spike.py`).

## What works

- **The slides are their own video frames.** The page is responsive, so a slide laid out in a
  540 x 960 frame is already composed for a phone (`phone_screens.py` shows all of them).
- **A hidden `iframe` with `srcdoc` gives that layout.** It has its own 540 x 960 viewport, so
  the phone rules of the style sheet apply while the page stays at desktop size. It is readable
  from the page that made it, also when that page was opened from disk, and it is allowed by the
  page's `default-src 'none'` policy. It holds no script: the page fits each slide from outside.
- **A browser draws markup into a picture only through SVG.** The frame's document, serialised
  with `XMLSerializer` and wrapped in `<svg><foreignObject>`, loads as an image from a `data:`
  address and is drawn on a canvas at twice its size, sharp. The canvas stays readable in all
  three browsers. System fonts and pictures given as `data:` addresses are drawn; an animation
  is drawn at its start, so the copy of a slide must not carry the class that starts one.
- **The browser's own encoder writes H.264.** `VideoEncoder` exists on a page opened from disk
  (it counts as a secure context) and accepts `avc1.640028` at 1080 x 1920 in all three. Pictures
  come out in display order, with no reordering, so the file needs no second set of timestamps.
- **Forty lines write the MP4.** `mp4.js` writes one video track with the index before the
  pictures. `ffprobe` reads H.264 High, 1080 x 1920, 30 pictures a second, every picture counted;
  `ffmpeg` decodes it whole without a message; macOS Quick Look draws its thumbnail.

## Orders of magnitude

Ten slides are drawn in a fraction of a second. The 1,185 pictures of a 39.5-second video are
encoded in about five seconds on a laptop, in each of the three browsers. The file is 8 to 9 MB.
Chrome and Firefox write limited-range colour (`yuv420p`), WebKit full-range (`yuvj420p`).

## What does not

- The rules that shrink a long number or a tall slide run in script, and an SVG image runs none:
  they must run in the frame before it is serialised.
- A slide copied from the page carries the sizes fitted for the desktop window; they are reset
  before the slide is fitted again.
- Safari itself was not driven, only the WebKit build Playwright ships.
- The video has no sound.
- Firefox's file shows a saturated colour a little darker than the page does; Chrome's and
  WebKit's match the page.

## Decision

Reuse the slides, encode with `VideoEncoder`, write the file with `mp4.js`. No library, no second
design, no fallback path: a browser without an H.264 encoder gets a sentence that says so.
