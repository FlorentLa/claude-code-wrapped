"""The opening side of the record."""

from .art import sleeve
from .formatting import day, h, month, number, percent, whole
from .layout import bars, heading, intro, spread, stats, table


YEAR_STATS = (("sessions", "Sessions"), ("prompts", "Prompts you typed"),
              ("talk_hours", "Hours in conversation (estimate)"),
              ("agent_hours", "Hours Claude worked"), ("active_days", "Days with prompts"),
              ("tool_calls", "Tool calls Claude made"))
HOURS = ("talk_hours", "agent_hours")
SHIPPED = (("lines_written", "Lines written to files"), ("files_changed", "Files changed"),
           ("commits", "Commits"), ("merge_requests", "Merge requests"), ("issues", "Issues"))


def count_slide(deck, key, theme, title, counts, fields):
    values = [(whole(counts[k]) if k in HOURS else counts[k], label) for k, label in fields if k in counts]
    if values:
        deck.add(key, theme, heading(key, title) + stats(values, "metric-wall"))


def guess(prompts):
    step = 10**max(1, len(str(prompts))-1)
    low = max(step, (prompts//step-1)*step)
    if low == prompts:
        low += step
    high = max(low+step, (prompts//step+2)*step)
    labels = [f"Under {number(low)}", f"{number(low)}–{number(high-1)}", f"{number(high)} or more"]
    right = 0 if prompts < low else 1
    buttons = []
    for i, label in enumerate(labels):
        feedback = ("Higher." if i < right else "Lower." if i > right else "Right.")
        buttons.append(f'<button class="choice" data-feedback="{feedback}">{label}</button>')
    return (f'<div class="guess-choices" data-total="{number(prompts)}">{"".join(buttons)}</div>'
            '<p class="answer" aria-live="polite"></p>')


def opening(deck, s, name):
    m = s.get("counts") or {}
    first, last = s.get("first_day"), s.get("last_day")
    lead = f"{name}, your" if name else "Your"
    dates = f"{day(first)} – {day(last)}" if first and last else ""
    deck.add("cover", "orange", (
        '<div class="cover"><div class="cover-copy"><h1 id="heading-cover">'
        f'<span>{h(lead)}</span> <strong>{h(s["year"])}</strong> '
        '<span>with Claude Code</span></h1>'
        f'<p class="cover-date">{h(dates)}</p><p class="local">Nothing here left your machine.</p>'
        f'</div>{sleeve()}</div>'
    ))
    months = s.get("months")
    if months and first:
        # The prompt history can start after the first day: name the month, never call it the first.
        peak = max(months, key=lambda row: row[1])
        pair = stats([(months[0][1], f'Prompts in {month(months[0][0])}')])
        if peak[0] != months[0][0]:
            pair += stats([(peak[1], f'Prompts in {month(peak[0])}, your fullest month')])
        story = f'<p class="caption">{h(s["opening_line"])}</p>' if s.get("opening_line") else ""
        left = intro("start", "Day one") + f'<p class="date-stamp">{h(day(first))}</p>' + story
        deck.add("start", "ivory", spread(f'<div>{left}</div>', f'<div class="pair">{pair}</div>'))
    if "prompts" in m:
        lead = intro("guess", "First, a guess", "How many prompts did you type this year?", 2)
        deck.add("guess", "blush", spread(lead, guess(m["prompts"])))
    count_slide(deck, "numbers", "ink", "Your year, counted", m, YEAR_STATS)
    if s.get("top_actions"):
        deck.add("actions", "blush", spread(intro("actions", "The work you leaned on", index=2),
                 bars(s["top_actions"], "Action", "Count")))
    for key, field, title, label, unit, color, index in (
        ("commands", "commands", "Commands you ran most", "Command", "Runs", "orange", 0),
        ("tools", "tools", "Tools beyond the shell", "Server", "Calls", "ink", 3),
        ("skills", "skills", "Skills you reached for", "Skill", "Uses", "blush", 2),
    ):
        rows = s.get(field)
        if rows:
            detail = (table(("Server", "Tool", "Calls"),
                            [(server, tool, number(n)) for server, tool, n in rows], "mono")
                      if field == "tools" else bars(rows, label, unit))
            deck.add(key, color, spread(intro(key, title, index=index), detail))
    if s.get("models") and s.get("replies"):
        total = s["replies"]
        rows = [(model, number(count), percent(count/total)) for model, count in s["models"]]
        lead = intro("models", "The models behind it", f'Shares of {number(total)} replies, rounded to 0.1%.')
        deck.add("models", "ivory", spread(lead, table(("Model", "Replies", "Share"), rows, "mono")))
    t = s.get("tokens") or {}
    if "total" in t:
        parts = (("input", "Input"), ("output", "Output"), ("cache_read", "Read from cache"),
                 ("cache_write", "Written to cache"))
        total = f'<p class="token-total">{number(t["total"])}</p><p class="caption">Total tokens</p>'
        detail = stats([(t[k], label) for k, label in parts if k in t], "token-parts")
        if "output" in t:
            novels = t["output"]/130000
            if 0 < novels < 1:
                equivalent = "less than one novel"
            else:
                rounded = round(novels, 1) if novels < 10 else round(novels)
                unit = "novel" if rounded == 1 else "novels"
                equivalent = f"about {number(rounded)} {unit}"
            detail += (f'<p class="anchor">At roughly 130,000 output tokens per novel, '
                       f'Claude wrote the equivalent of <b>{equivalent}.</b></p>')
        deck.add("tokens", "ink", heading("tokens", "Tokens") + total + detail)
    count_slide(deck, "shipped", "orange", "What you shipped", m, SHIPPED)

