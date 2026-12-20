"""The people, places and final pressing."""

from .art import motif, pressing_art, seal
from .card import FACTS, share_card
from .formatting import h, month, number, percent, whole
from .layout import bars, heading, intro, spread, stats, table


def calendar_tiles(rows):
    items = []
    for stamp, key, title, word in rows:
        label = f'<span class="tile-word">{h(word)}</span>' if word else ""
        items.append(f'<li>{seal(key, 40)}<div><small><time datetime="{h(stamp)}" title="{h(month(stamp))}">'
                     f'{h(month(stamp, True))}</time></small>'
                     f'<strong>{h(title)}</strong>{label}</div></li>')
    return '<ul class="tiles">' + "".join(items) + "</ul>"


def title_spread(s, art):
    title = s["title"]
    lead = (f'<div class="reveal-lead"><h2 id="heading-title"><small>This year you played</small> '
            f'<strong>{h(title["name"])}</strong></h2><p>{h(title["line"])}</p></div>')
    rows = s.get("title_mix") or []
    mix = ""
    if rows:
        items = "".join(f'<li><span class="mix-mark" title="{h(key)}" aria-label="{h(key)}">'
                        f'{seal(key, 22)}</span><span>{h(name)}</span>'
                        f'<b>{percent(share)}</b></li>'
                        for key, name, share in rows)
        mix = f'<div class="mix"><h3>Your mix</h3><ul>{items}</ul></div>'
    habits = ""
    if s.get("habits"):
        items = "".join(f'<li>{h(habit)}</li>' for habit in s["habits"])
        habits = f'<div class="habits"><h3>Your habits</h3><ul>{items}</ul></div>'
    disc = f'<svg class="pressing" aria-hidden="true" viewBox="0 0 220 220">{pressing_art(title["key"], art.get("mascot"))}</svg>'
    return (f'<div class="reveal"><div class="record">{disc}</div>'
            f'{lead}<div class="liner">{mix}{habits}</div></div>')


def times(count):
    return {1: "once", 2: "twice"}.get(count, f"{number(count)} times")


def note(s, name):
    """A few lines from Claude's side of the year, made of counts only."""
    m = s.get("counts") or {}
    lines = []
    if m.get("agent_hours"):
        line = f'I worked {number(whole(m["agent_hours"]))} hours for you this year'
        if m.get("peak_agents", 0) > 1:
            line += f', at times as {number(m["peak_agents"])} agents at once'
        lines.append(line + ".")
    if m.get("interruptions"):
        lines.append(f'You stopped me mid-turn {times(m["interruptions"])}. You were probably right.')
    if m.get("compactions"):
        lines.append(f'My context filled up {times(m["compactions"])}. I kept the thread and we carried on.')
    if m.get("commits"):
        lines.append(f'Together we made {number(m["commits"])} commit{"" if m["commits"] == 1 else "s"}.')
    if not lines:
        return ""
    hello = f'Dear {h(name)},' if name else "Hello,"
    content = "".join(f"<p>{text}</p>" for text in lines)
    return (f'<div class="letter"><p>{hello}</p>{content}<footer>'
            f'<p class="signature">Claude</p><p>Until {int(s["year"])+1}.</p></footer></div>')


def identity(deck, s, name, art):
    m = s.get("counts") or {}
    if s.get("agent_kinds"):
        values = [(m[k], label) for k, label in (("agents_launched", "Agents launched"),
                  ("named_agents", "Agents given a name")) if k in m]
        deck.add("agents", "ink", spread('<div>' + heading("agents", "Agents you launched")
                 + stats(values, "agent-facts") + '</div>', bars(s["agent_kinds"], "Kind of agent", "Runs")))
    if s.get("folders"):
        rows = [(folder, number(sessions), number(prompts)) for folder, sessions, prompts in s["folders"]]
        deck.add("folders", "ivory", spread(intro("folders", "Your projects", index=1),
                 table(("Folder", "Sessions", "Prompts"), rows, "mono")))
    learned = s.get("learned")
    if learned:
        labels = {"feedback": "Ways of working you taught it", "user": "Things it knows about you",
                  "project": "Facts about your projects", "reference": "Pointers it keeps"}
        rows = [(kind, labels.get(kind, kind), number(count)) for kind, count in learned.items()]
        deck.add("learned", "blush", spread(intro("learned", "What Claude learned", index=2),
                 table(("Kind", "What it remembers", "Count"), rows)))
    if s.get("titles_by_month"):
        deck.add("months", "ivory", heading("months", "A title for each month") + calendar_tiles(s["titles_by_month"]))
    if s.get("title"):
        deck.add("title", "ink", title_spread(s, art))
    if s.get("one_line"):
        deck.add("line", "orange", '<div class="quote">' + heading("line", "The short version")
                 + f'<blockquote>{h(s["one_line"])}</blockquote>{motif(2)}</div>')
    letter = note(s, name)
    if letter:
        deck.add("note", "blush", spread(intro("note", "A note from Claude", index=1), letter))
    card = ""
    if s.get("title") and s.get("one_line") and all(k in m for k, _ in FACTS):
        card = share_card(s, name, art)
        control = ('<div class="takeaway"><button class="download" id="download"><svg viewBox="0 0 24 24" '
                   'aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4"/></svg>Save the card</button>'
                   '<button class="download" id="video"><svg viewBox="0 0 24 24" aria-hidden="true">'
                   '<path d="M7 3h10v18H7zm3 6v6l5-3z"/></svg>Save the video</button></div>'
                   '<span class="sr" id="download-status" aria-live="polite"></span>'
                   '<p id="video-status" aria-live="polite"></p>')
        deck.add("card", "ivory", '<div class="card-layout"><div>' + heading("card", "Take the card") + control
                 + f'</div><div id="share-art">{card}</div></div>')
    if s.get("method_notes"):
        paragraphs = "".join(f'<p>{h(text)}</p>' for text in s["method_notes"])
        deck.add("method", "ivory", heading("method", "Method") + f'<div class="notes">{paragraphs}</div>')
    deck.add("closing", "ink", f'<div class="closing"><div><h2 id="heading-closing">That was {int(s["year"])}.</h2>'
             f'<p class="farewell">Same time next year.</p>'
             f'<p class="unofficial">An unofficial recap. Not affiliated with Anthropic.</p></div>{motif(0)}</div>')
    return card
