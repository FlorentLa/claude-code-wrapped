"""Charts and spreads for patterns in time and language."""

import calendar

from .art import sunlight
from .formatting import day, h, month, number
from .layout import bars, heading, intro, spread, stats, table


def month_chart(months):
    peak = max(count for _, count in months) or 1
    items = []
    for stamp, count in months:
        items.append(
            f'<li class="{"peak-month" if count == peak else ""}" style="--height:{100*count/peak:.4f}%">'
            f'<span class="month-name"><abbr title="{h(month(stamp))}">{h(month(stamp, True))}</abbr></span>'
            f'<div class="month-track"><i aria-hidden="true"></i><span class="month-count">{number(count)}</span></div></li>'
        )
    return '<figure><figcaption>Prompts per month</figcaption><ol class="months">' + "".join(items) + "</ol></figure>"


def heat_color(count, peak):
    amount = count/peak if peak else 0
    start, end = (241, 230, 223), (198, 97, 63)
    return "#" + "".join(f"{round(a+(b-a)*amount):02x}" for a, b in zip(start, end))


def heatmap(grid):
    peak = max(max(row) for row in grid)
    day_index, hour = next((d, row.index(peak)) for d, row in enumerate(grid) if peak in row)
    detail = f'{calendar.day_name[day_index]} at {hour:02d}:00 · {number(peak)} prompts'
    rows = []
    for weekday, counts in enumerate(grid):
        cells = []
        for hr, count in enumerate(counts):
            label = f"{calendar.day_name[weekday]} {hr:02d}:00, {number(count)} prompts"
            selected = ' class="peak-cell"' if (weekday, hr) == (day_index, hour) else ""
            cells.append(f'<td{selected} style="background:{heat_color(count, peak)}" title="{label}">'
                         f'<span class="sr">{label}</span></td>')
        rows.append(f'<tr><th scope="row">{calendar.day_abbr[weekday]}</th>{"".join(cells)}</tr>')
    axis = "".join(f'<th scope="col"><span class="{"sr" if i % 3 else "tick"}">{i:02d}</span></th>'
                   for i in range(len(grid[0])))
    return ('<figure class="heat"><figcaption>Fullest hour of the week</figcaption>'
            f'<p class="peak-slot">{detail}</p><table aria-label="Prompts by weekday and hour">'
            f'<thead><tr><th scope="col">Hour</th>{axis}</tr></thead><tbody>{"".join(rows)}</tbody></table>'
            f'<div class="heat-key">0 <i></i> {number(peak)} prompts</div></figure>')


def comparison(rows):
    headers = ["Month"] + [month(stamp) for stamp, *_ in rows]
    labels = ("Prompts on a day you typed", "Tool calls by Claude for each prompt", "Agents launched for every 100 prompts")
    cells = [[label] + [number(row[i]) for row in rows] for i, label in enumerate(labels, 1)]
    return table(headers, cells, "comparison")


def word_cloud(items):
    peak = max(count for _, count in items) or 1
    words = [f'<li style="--weight:{(count/peak)**0.5:.4f}"><span>{h(word)}</span>'
             f'<small>{number(count)}</small></li>' for word, count in items]
    return '<ul class="word-cloud">' + "".join(words) + '</ul>'


def rhythm(deck, s):
    m = s.get("counts") or {}
    if s.get("months"):
        foot = []
        if s.get("fullest_day"):
            date, count = s["fullest_day"]
            foot.append(("Fullest day", f'{day(date)} · {number(count)} prompts'))
        if s.get("top_hour") is not None:
            foot.append(("Hour you type most", f'{s["top_hour"]:02d}:00'))
        if "days_in_a_row" in m:
            foot.append(("Days in a row", f'{number(m["days_in_a_row"])} days'))
        facts = "".join(f'<div><dt>{h(k)}</dt><dd>{h(v)}</dd></div>' for k, v in foot)
        deck.add("rhythm", "ivory", heading("rhythm", "When you work") + month_chart(s["months"])
                 + f'<dl class="strip">{facts}</dl>')
    if s.get("first_and_latest"):
        deck.add("growth", "blush", heading("growth", "From start to now") + comparison(s["first_and_latest"]))
    if s.get("week_grid") and all(s["week_grid"]):
        deck.add("week", "ivory", heading("week", "A week of yours") + heatmap(s["week_grid"]))
    if s.get("quarters"):
        panels = []
        for part, count, action in s["quarters"]:
            panels.append(f'<li>{sunlight(part)}<h3>{h(part)}</h3><p class="day-count">{number(count)}</p>'
                          f'<p>Prompts</p><p class="day-action">{h(action)}</p></li>')
        lead = intro("clock", "Around the clock",
                     "What stood out in each quarter of your day, set against the whole day.")
        deck.add("clock", "orange", lead + f'<ul class="day-panels">{"".join(panels)}</ul>')
    big = s.get("standout_day")
    if big:
        stamp = f'{calendar.day_name[big["weekday"]]}, {day(big["date"])}'
        lead = intro("standout", "The day that stood out", stamp)
        poster = (f'<p class="billboard">{number(big["prompts"])}</p><p class="bill-label">Prompts you typed</p>'
                  + stats([(big["sessions"], "Sessions"), (big["tool_calls"], "Tool calls Claude made")], "duo")
                  + f'<p class="action">Mostly <strong>{h(big["action"])}</strong></p>')
        deck.add("standout", "ink", spread(lead, poster))
    words = s.get("words") or {}
    if words.get("cloud"):
        deck.add("words", "blush", intro("words", "Words you kept typing", "Number of prompts containing each word.")
                 + word_cloud(words["cloud"]))
    if words.get("phrases"):
        rows = [(f'“{phrase}”', count) for phrase, count in words["phrases"]]
        deck.add("sayings", "ink", spread(intro("sayings", "Your sayings", index=3),
                 bars(rows, "Phrase", "Count")))
    fields = (("longest_session_prompts", "Prompts in your longest session"),
              ("most_sessions_in_a_day", "Most sessions in one day"),
              ("longest_talk_hours", "Hours in your longest unbroken conversation"),
              ("longest_stretch_hours", "Hours in the longest stretch one agent worked without a pause"),
              ("peak_agents", "Agents working at once"),
              ("compactions", "Times the context filled up and was summarised"),
              ("interruptions", "Times you stopped Claude mid-turn"))
    values = [(m[k], label) for k, label in fields if k in m]
    if values:
        deck.add("records", "ivory", heading("records", "Your records") + stats(values, "records"))

