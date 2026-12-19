"""Geometric artwork for the record sleeve and its five pressings."""

from .formatting import h


def ribbons(paths):
    return "".join(f'<path d="{path}"/>' for path in paths)


def mark(key):
    """Draw in a common 100-unit square so the same cut fits every sleeve."""
    if key == "conductor":
        return ribbons(f"M{9+i*13} {30-i*3}l10 -4v41l-19 17v-14l9 -8z"
                       for i in range(6))
    if key == "producer":
        return ribbons(f"M{x} {y}l29 -9v17l-29 9z"
                       for x, y in [(11, 66), (44, 56), (25, 43), (58, 33), (40, 20)])
    if key == "arranger":
        return ribbons(f"M{7+i*13} {85-i*4}v-39l35 -33v13l-25 24v32z"
                       for i in range(5))
    if key == "digger":
        blade = '<path d="M50 7q26 -2 36 19l-37 8 15 -12z" transform="rotate({} 50 50)"/>'
        return "".join(blade.format(i*60) for i in range(6))
    if key == "engineer":
        return ribbons(f"M7 {29+i*11}q21 -24 42 -2t44 -4v7q-23 26 -45 3t-41 5z"
                       for i in range(5))
    return ""


def seal(key, size=100):
    return (f'<svg class="seal" width="{size}" height="{size}" viewBox="0 0 100 100" '
            f'aria-hidden="true" fill="currentColor">{mark(key)}</svg>')


def pressing_art(key, mascot=None):
    """A record whose label carries Claude Code's mascot, or the title's own mark without one."""
    rings = "".join(f'<circle cx="110" cy="110" r="{r}"/>' for r in range(83, 108, 3))
    if mascot:
        # The mascot is 47 by 38: drawn whole and undistorted, with clear space around it.
        label = (f'<circle cx="110" cy="110" r="77" fill="#f2f3fb"/>'
                 f'<image href="{h(mascot)}" x="58" y="68" width="104" height="84"/>')
    else:
        label = (f'<circle cx="110" cy="110" r="77" fill="#e1fa76"/>'
                 f'<g fill="#191a30" transform="translate(43 43) scale(1.34)">{mark(key)}</g>')
    return (f'<circle cx="110" cy="110" r="109" fill="#191a30" stroke="#c7c8ff" stroke-width=".6"/>'
            f'<g stroke="#c7c8ff" fill="none" opacity=".64" stroke-width=".65">{rings}</g>{label}')


def sunlight(part):
    drawings = {
        "mornings": '<path d="M18 42a32 32 0 0 1 64 0z"/><path d="M8 47h84M14 53h72M25 59h50" fill="none"/>',
        "afternoons": '<circle cx="50" cy="34" r="23"/><circle cx="50" cy="34" r="29" fill="none"/>',
        "evenings": '<path d="M18 31a32 32 0 0 0 64 0z"/><path d="M8 26h84M14 20h72M25 14h50" fill="none"/>',
        "nights": '<path d="M65 8a29 29 0 1 0 12 46A33 33 0 0 1 65 8z"/>',
    }
    art = drawings.get(part.lower(), "")
    if not art:
        return ""
    return (f'<svg class="sun" viewBox="0 0 100 68" aria-hidden="true">'
            f'<g fill="currentColor" stroke="currentColor" stroke-width="2">{art}</g></svg>')


def motif(index=0):
    # Offset ellipses give the print its folded edge without a raster texture.
    if index == 1:
        curves = "".join(f'<path d="M{20+i*2} {75-i*2}l76 -35 63 56 -72 64z"/>'
                         for i in range(21))
    elif index == 2:
        curves = "".join(f'<ellipse cx="100" cy="100" rx="76" ry="33" transform="rotate({i*7} 100 100)"/>'
                         for i in range(23))
    elif index == 3:
        curves = "".join(f'<path d="M{20+i*3} {140-i}c9 -139 74 -89 37 -20s46 63 58 -45"/>'
                         for i in range(21))
    else:
        curves = "".join(f'<ellipse cx="{71+i*2.85}" cy="100" rx="35" ry="{82-i*1.7}"/>'
                         for i in range(21))
    angle = (-40, -14, 12, -8)[index % 4]
    return (f'<svg class="motif" aria-hidden="true" viewBox="0 0 200 200">'
            f'<g transform="rotate({angle} 100 100)" fill="none" stroke="currentColor" '
            f'stroke-width="1.6">{curves}</g></svg>')


def sleeve():
    grooves = "".join(f'<circle cx="377" cy="225" r="{r}"/>' for r in range(70, 194, 5))
    loops = "".join(f'<ellipse cx="{123+i*4.6}" cy="219" rx="63" ry="{165-i*2.6}"/>'
                    for i in range(25))
    ticks = "".join(f'<path d="M{36+i*4} 367v{7+(i%4)*2}"/>' for i in range(17))
    return f"""<svg class="sleeve" viewBox="-26 -3 611 459" aria-hidden="true">
    <defs><linearGradient id="vinyl" x1="0" x2="1" y1="0" y2="1">
    <stop stop-color="#161729"/><stop offset=".25" stop-color="#373853"/>
    <stop offset=".44" stop-color="#151626"/><stop offset=".68" stop-color="#20213a"/>
    <stop offset=".82" stop-color="#464760"/><stop offset="1" stop-color="#151626"/>
    </linearGradient></defs>
    <g transform="rotate(-9 301 234)">
    <circle cx="377" cy="225" r="195" fill="url(#vinyl)" stroke="#a4a5e5" stroke-width="1.2"/>
    <g fill="none" stroke="#b9b8ec" stroke-width=".8" opacity=".41">{grooves}</g>
    <circle cx="377" cy="225" r="63" fill="#c7c8ff"/>
    <circle cx="377" cy="225" r="47" fill="none" stroke="#6b68b5"/>
    <circle cx="377" cy="225" r="6" fill="#25275e"/>
    <path d="M16 29h363v85q-15 23 0 46v231H16z" fill="#e1fa76"/>
    <g fill="none" stroke="#191a30" stroke-width="3" transform="rotate(35 170 212)">{loops}</g>
    <path d="M31 59V44h16m302 0h15v15m-15 317h15v-15" fill="none" stroke="#191a30" stroke-width="1.5"/>
    <g fill="none" stroke="#191a30" stroke-width="2">{ticks}</g>
    </g></svg>"""

