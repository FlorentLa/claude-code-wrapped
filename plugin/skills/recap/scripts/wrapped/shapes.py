"""The shape of a year of prompts: months, days, hours, quarters of the day, sessions and folders."""
import datetime as dt
from collections import Counter, defaultdict

from .tables import GAP_MIN, quarter_of


def day_key(local):
    return local.tm_year * 10000 + local.tm_mon * 100 + local.tm_mday


def to_date(key):
    return dt.date(key // 10000, key // 100 % 100, key % 100)


def month_of(key):
    return "%04d-%02d" % (key // 10000, key // 100 % 100)


def talk_hours(times):
    """Hours in conversation and the longest unbroken conversation, from prompt times in order."""
    limit = GAP_MIN * 60
    runs = [0.0]
    for earlier, later in zip(times, times[1:]):
        if later - earlier <= limit:
            runs[-1] += later - earlier
        else:
            runs.append(0.0)
    return sum(runs) / 3600.0, max(runs) / 3600.0


def days_in_a_row(days):
    """The longest run of consecutive days among day keys."""
    ordinals = sorted(to_date(day).toordinal() for day in days)
    longest = start = 0
    for index, ordinal in enumerate(ordinals):
        if index and ordinal - ordinals[index - 1] != 1:
            start = index
        longest = max(longest, index - start + 1)
    return longest


def shape(prompts, on_disk):
    """Count prompts by month, day, hour, weekday, quarter of the day, session and folder.

    on_disk is the set of sessions that still have a transcript: covered_months counts the prompts
    typed in those, the only ones that can be set beside what Claude did.
    """
    out = {key: Counter() for key in ("months", "days", "hours", "weekdays", "quarters", "sessions",
                                      "covered_months", "folder_prompts")}
    out.update((key, defaultdict(set)) for key in ("day_sessions", "month_sessions", "folder_sessions"))
    out["week_grid"] = [[0] * 24 for _ in range(7)]
    for prompt in prompts:
        local = prompt.local
        day = day_key(local)
        month = month_of(day)
        out["months"][month] += 1
        out["days"][day] += 1
        out["hours"][local.tm_hour] += 1
        out["weekdays"][local.tm_wday] += 1
        out["quarters"][quarter_of(local.tm_hour)] += 1
        out["week_grid"][local.tm_wday][local.tm_hour] += 1
        out["sessions"][prompt.session] += 1
        out["day_sessions"][day].add(prompt.session)
        out["month_sessions"][month].add(prompt.session)
        if prompt.session in on_disk:
            out["covered_months"][month] += 1
        if prompt.place:
            out["folder_sessions"][prompt.place].add(prompt.session)
            out["folder_prompts"][prompt.place] += 1
    out["talk_hours"], out["longest_talk_hours"] = talk_hours([p.when for p in prompts])
    return out
