"""Typesetting primitives for the full-screen booklet."""

from .art import motif
from .formatting import h, number


# The order of the slides: what you typed, what Claude did, then the two together.
ORDER = ("cover", "guess", "numbers", "start", "rhythm", "week", "clock", "words", "sayings", "folders",
         "actions", "commands", "tools", "skills", "models", "tokens", "shipped", "agents", "learned",
         "standout", "records", "growth", "months", "title", "line", "note", "card", "method", "closing")
# The slides of the video, with the seconds each one stays: counts and the title, never a name or a word of yours.
STORY = {"cover": 2.5, "numbers": 4.5, "rhythm": 4, "clock": 4.5, "actions": 4, "tokens": 4, "shipped": 4,
         "title": 5, "line": 4, "closing": 3}


class Deck:
    def __init__(self):
        self.slides = {}

    def add(self, key, color, content):
        self.slides[key] = (color, content)

    @property
    def pages(self):
        """The slides that were added, in the deck's order; all but the first start hidden."""
        keys = [key for key in ORDER if key in self.slides]
        return [f'<section id="{key}" data-theme="{self.slides[key][0]}" aria-roledescription="slide" '
                f'aria-labelledby="heading-{key}"'
                + (f' data-seconds="{STORY[key]}"' if key in STORY else "") + (" hidden" if key != keys[0] else "")
                + f'><div class="frame"><div class="composition">{self.slides[key][1]}</div></div></section>'
                for key in keys]


def heading(key, title):
    return f'<h2 id="heading-{key}">{h(title)}</h2>'


def intro(key, title, caption="", index=None):
    note = f'<p class="caption">{h(caption)}</p>' if caption else ""
    art = motif(index) if index is not None else ""
    return f'<div class="intro">{heading(key, title)}{note}{art}</div>'


def spread(lead, body, extra=""):
    return f'<div class="spread {extra}">{lead}<div class="detail">{body}</div></div>'


def stats(values, style=""):
    cells = "".join(f'<div><dt>{h(label)}</dt><dd>{number(value)}</dd></div>'
                    for value, label in values)
    return f'<dl class="stats {style}">{cells}</dl>'


def table(headers, rows, style=""):
    names = "".join(f'<th scope="col">{h(name)}</th>' for name in headers)
    body = []
    for row in rows:
        cells = "".join(f'<td>{h(cell)}</td>' for cell in row[1:])
        body.append(f'<tr><th scope="row">{h(row[0])}</th>{cells}</tr>')
    return f'<table class="{style}"><thead><tr>{names}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def bars(rows, label, unit):
    high = max((count for _, count in rows), default=0)
    content = []
    for text, value in rows:
        width = 100*value/high if high else 0
        content.append(f'<div class="bar-row"><dt>{h(text)}</dt><dd>{number(value)}</dd>'
                       f'<i aria-hidden="true" style="--amount:{width:.4f}%"></i></div>')
    return (f'<div class="table-head"><span>{h(label)}</span><span>{h(unit)}</span></div>'
            f'<dl class="bars">{"".join(content)}</dl>')

