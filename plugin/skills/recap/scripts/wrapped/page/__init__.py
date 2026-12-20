"""Render Claude Code Wrapped as an offline booklet and share card."""

from functools import lru_cache
from pathlib import Path

from .formatting import h
from .identity import identity
from .layout import Deck
from .opening import opening
from .rhythm import rhythm


@lru_cache(maxsize=None)
def asset(filename):
    return (Path(__file__).parent / filename).read_text(encoding="utf-8")


def render(summary, name=None, art=None):
    """Draw the page and the card. art may hold Claude Code's own "logo" and "mascot" as data URIs."""
    art = art or {}
    deck = Deck()
    opening(deck, summary, name)
    rhythm(deck, summary)
    card = identity(deck, summary, name, art)
    brand = f'<img src="{h(art["logo"])}" alt="">' if art.get("logo") else ""
    before, after = asset("shell.html").split("<!-- booklet -->")
    # Substitute the shell before inserting user text so it cannot become a template.
    styles = "\n".join(asset(f) for f in ("base.css", "spreads.css", "charts.css", "reveal.css", "small.css"))
    scripts = "\n".join(asset(f) for f in ("tools.js", "player.js", "mp4.js", "video.js"))
    before = (before.replace("/* styles */", styles).replace("{{year}}", h(summary["year"]))
              .replace("{{brand}}", brand))
    after = after.replace("/* player */", scripts)
    return before + "\n".join(deck.pages) + after, card

