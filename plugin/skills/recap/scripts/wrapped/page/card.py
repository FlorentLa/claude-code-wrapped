"""The portable face of the sleeve."""

import textwrap

from .art import pressing_art
from .formatting import h, number, whole


FACTS = (("prompts", "Prompts you typed"),
         ("talk_hours", "Hours talking (est.)"),
         ("agent_hours", "Hours Claude worked"),
         ("active_days", "Days with prompts"))
HOURS = ("talk_hours", "agent_hours")


def lettering(x, y, content, size, weight=500, fill="#faf9f5", limit=None):
    # Long names and titles stay on their own line in a system-font rasterizer.
    fit = ""
    if limit and len(str(content)) * size * 0.58 > limit:
        fit = f' textLength="{limit}" lengthAdjust="spacingAndGlyphs"'
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}"{fit}>{h(content)}</text>')


def paragraph(x, top, content, width, height, size):
    # Balance wrapped lines within a fixed print area across different system fonts.
    while True:
        capacity = max(1, int(width / (size * .55)))
        lines = textwrap.wrap(content, width=capacity)
        if len(lines) * size * 1.22 <= height or size <= 1:
            break
        size -= 1
    if len(lines) > 1:
        low, high = 1, capacity
        while low < high:
            middle = (low + high) // 2
            if len(textwrap.wrap(content, width=middle)) <= len(lines):
                high = middle
            else:
                low = middle + 1
        lines = textwrap.wrap(content, width=low)
    return "".join(lettering(x, top + size + round(i*size*1.22), line, size, 400, limit=width)
                   for i, line in enumerate(lines))


def share_card(summary, name, art):
    """The card holds counts and the title only; its pictures are Claude Code's own, when found."""
    title = summary["title"]
    counts = summary["counts"]
    orange = "#d97757"
    soft = "#eeccbe"
    lead = (f"{name}, your" if name else "Your") + f' title for {summary["year"]}'
    drawn = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" '
        'viewBox="0 0 1200 630" role="img" aria-label="Claude Code Wrapped share card">',
        '<rect width="1200" height="630" fill="#20110a"/>',
        '<g font-family="Helvetica Neue, Helvetica, Arial, sans-serif">',
        (f'<image href="{h(art["logo"])}" x="55" y="30" width="46" height="46"/>' if art.get("logo") else ""),
        lettering(117 if art.get("logo") else 55, 64, f'Claude Code Wrapped {summary["year"]}', 29, 650),
        f'<text x="1145" y="62" text-anchor="end" font-size="17" fill="{soft}">'
        'Unofficial, not affiliated with Anthropic</text>',
        '<path d="M55 91h1090M55 390h1090M55 515h1090" stroke="#615750"/>',
        lettering(55, 160, lead, 29, 450, soft, 720),
        lettering(51, 249, title["name"], 79, 700, orange, 810),
    ]
    drawn.append(paragraph(55, 275, title["line"], 802, 101, 27))
    if art.get("mascot"):
        drawn.append(f'<g transform="translate(873 103) scale(1.24)">{pressing_art(title["key"], art["mascot"])}</g>')
    for i, (field, label) in enumerate(FACTS):
        x = 55 + i*278
        value = whole(counts[field]) if field in HOURS else counts[field]
        drawn.append(lettering(x, 452, number(value), 48, 650, limit=252))
        drawn.append(lettering(x, 488, label, 23, 400, soft))
    drawn.append(paragraph(55, 538, summary["one_line"], 1090, 76, 28))
    return "".join(drawn) + "</g></svg>"

