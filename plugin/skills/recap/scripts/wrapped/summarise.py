"""Turn the counts into the summary every slide is drawn from."""
import datetime as dt
import re
from collections import Counter, defaultdict

from . import story
from .history import BUILT_IN
from .scan import TOKEN_KINDS
from .shapes import days_in_a_row, month_of, shape, to_date
from .tables import ACTIONS, PLUMBING, QUARTERS, TITLES
from .words import count_words

VERSION = 1
QUIET_MONTH = 200    # a month whose actions weigh less than this earns no title
ENOUGH_PROMPTS = 20  # a month with fewer prompts in sessions that kept their transcript is not compared


def weigh(actions):
    """The weight of each title's group of actions."""
    return {title: sum(weight * actions.get(action, 0) for action, weight in spec[2].items())
            for title, spec in TITLES.items()}


def _model_name(raw):
    """One model is logged under several names (a region prefix, a date, a context size): fold them."""
    name = re.sub(r"^(?:[a-z-]+\.)?(?:anthropic\.)?(?:claude-)?", "", raw)
    return re.sub(r"(?:\[1m\]|-1m|-v\d+(?::\d+)?|-\d{8})+$", "", name)


def _first_and_latest(human, monthly):
    """The first and the latest month that can be compared, each as: prompts on a day with prompts,
    then tool calls per prompt and agents launched per 100 prompts. The last two are taken over the
    sessions that kept their transcript, so a month that lost most of its transcripts still compares."""
    days_typing = Counter(month_of(day) for day in human["days"])
    months = [month for month in sorted(human["covered_months"]) if human["covered_months"][month] >= ENOUGH_PROMPTS]
    if len(months) < 2:
        return []
    return [[month, round(human["months"][month] / float(days_typing[month]), 1),
             round(monthly["tools"][month] / float(human["covered_months"][month]), 1),
             round(100.0 * monthly["actions"][month]["agent"] / human["covered_months"][month], 1)]
            for month in (months[0], months[-1])]


def _quarters(human, agent, actions):
    """For each quarter of the day with prompts: how many, and the action whose share of that
    quarter exceeds its share of the whole day by the most."""
    everything = float(sum(actions.values()))
    out = []
    for index, name in enumerate(QUARTERS):
        here = Counter({action: count for (quarter, action), count in agent["quarter_actions"].items()
                        if quarter == index})
        total = float(sum(here.values()))
        if human["quarters"][index] and total:
            ahead = max(sorted(here), key=lambda action: here[action] / total - actions[action] / everything)
            out.append([name, human["quarters"][index], ACTIONS[ahead]])
    return out


def _standout_day(human, agent):
    """The day Claude made the most tool calls, and what that day was made of."""
    day = max(agent["day_tools"], key=lambda key: (agent["day_tools"][key], key))
    that_day = Counter({action: count for (key, action), count in agent["day_actions"].items() if key == day})
    return {"date": to_date(day).isoformat(), "weekday": to_date(day).weekday(), "prompts": human["days"][day],
            "sessions": len(human["day_sessions"].get(day, ())), "tool_calls": agent["day_tools"][day],
            "action": ACTIONS[that_day.most_common(1)[0][0]] if that_day else None}


def summarise(year, entries, driven, agent, read, learned, counts_only=False):
    """entries are the person's own entries of the prompt box; driven is how many sessions were left out."""
    prompts = [entry for entry in entries if entry.command is None]
    slash = Counter(entry.command for entry in entries if entry.command)
    on_disk = set(read["sessions_on_disk"])
    human = shape(prompts, on_disk)
    done = agent["n"]

    actions = Counter()
    monthly = {"actions": defaultdict(Counter), "tools": Counter()}
    for (day, action), count in agent["day_actions"].items():
        actions[action] += count
        monthly["actions"][month_of(day)][action] += count
    for day, count in agent["day_tools"].items():
        monthly["tools"][month_of(day)] += count

    weights = weigh(actions)
    weight = float(sum(weights.values()))
    title = max(weights, key=weights.get) if weight else None
    words = {"cloud": [], "phrases": [], "month_words": {}} if counts_only else \
        count_words(("%04d-%02d" % (p.local.tm_year, p.local.tm_mon), p.text) for p in prompts)
    titles_by_month = []
    for month in sorted(monthly["actions"]):
        month_weights = weigh(monthly["actions"][month])
        if sum(month_weights.values()) >= QUIET_MONTH:
            key = max(month_weights, key=month_weights.get)
            titles_by_month.append([month, key, TITLES[key][0], words["month_words"].get(month)])

    fullest_day = human["days"].most_common(1)
    top_hour = human["hours"].most_common(1)
    top_weekday = human["weekdays"].most_common(1)
    counts = {
        "sessions": len(human["sessions"]),
        "prompts": len(prompts),
        "active_days": len(human["days"]),
        "days_in_a_row": days_in_a_row(human["days"]),
        "talk_hours": round(human["talk_hours"], 1),
        "longest_talk_hours": round(human["longest_talk_hours"], 1),
        "longest_session_prompts": max(human["sessions"].values(), default=0),
        "most_sessions_in_a_day": max((len(sessions) for sessions in human["day_sessions"].values()), default=0),
        "slash_commands": sum(slash.values()),
        "tool_calls": done["tool_calls"],
        "most_tool_calls_in_a_day": max(agent["day_tools"].values(), default=0),
        "agent_hours": round(done["work_seconds"] / 3600.0, 1),
        "longest_stretch_hours": round(agent["longest_stretch"] / 3600.0, 1),
        "peak_agents": max(agent["minutes"].values(), default=0),
        "agents_launched": actions["agent"],
        "named_agents": len(agent["named"]),
        "files_changed": len(agent["files"]),
        "lines_written": done["lines_written"],
        "commits": done["commits"],
        "merge_requests": done["merge_requests"],
        "issues": done["issues"],
        "compactions": done["compactions"],
        "interruptions": done["interruptions"],
    }
    tokens = dict.fromkeys(TOKEN_KINDS, 0)
    for (_day, kind), count in agent["day_tokens"].items():
        tokens[kind] += int(count)
    tokens["total"] = sum(tokens.values())
    starts = [day for day in (min(human["days"], default=None), agent["first_day"]) if day is not None]
    first_day = min(starts) if starts else None
    models = Counter()
    for raw, replies in agent["models"].items():
        models[_model_name(raw)] += replies
    covered = sum(1 for session in human["sessions"] if session in on_disk)
    share = int(round(100.0 * sum(human["covered_months"].values()) / (len(prompts) or 1)))
    weekday = top_weekday[0][0] if top_weekday else None
    hour = top_hour[0][0] if top_hour else None

    summary = {
        "claude_wrapped": VERSION,
        "year": year,
        "made_on": dt.date.today().isoformat(),
        "first_day": to_date(first_day).isoformat() if first_day else None,
        "last_day": to_date(max(human["days"])).isoformat() if human["days"] else None,
        "opening_line": story.opening_line(first_day, human["months"]),
        "counts": counts,
        "actions": dict(actions),
        "tokens": tokens,
        "title": {"key": title, "name": TITLES[title][0], "line": TITLES[title][1]} if title else None,
        "title_mix": sorted(([key, TITLES[key][0], round(value / weight, 4)] for key, value in weights.items()),
                            key=lambda row: -row[2]) if weight else [],
        "habits": story.habits(human, len(prompts)),
        "one_line": story.one_line(title, actions, weekday, hour) if title else None,
        "top_actions": [[ACTIONS[action], count] for action, count in actions.most_common(5)],
        "commands": [[name, count] for name, count in agent["cmds"].most_common()
                     if name != "other" and name not in PLUMBING][:5],
        "models": [[name, count] for name, count in models.most_common(5)],
        "replies": sum(models.values()),
        "months": [[month, human["months"][month]] for month in sorted(human["months"])],
        "fullest_day": [to_date(fullest_day[0][0]).isoformat(), fullest_day[0][1]] if fullest_day else None,
        "top_hour": hour,
        "top_weekday": weekday,
        "week_grid": human["week_grid"],
        "quarters": _quarters(human, agent, actions),
        "first_and_latest": _first_and_latest(human, monthly),
        "titles_by_month": titles_by_month,
        "learned": dict(sorted(learned.items(), key=lambda item: -item[1])),
        "coverage": {"sessions": len(human["sessions"]), "sessions_with_transcript": covered,
                     "prompts_share_percent": share, "sessions_left_out": driven},
        "read": {key: value for key, value in read.items() if key != "sessions_on_disk"},
    }
    if agent["day_tools"]:
        summary["standout_day"] = _standout_day(human, agent)
    if not counts_only:
        # A skill of a plugin is logged as plugin:skill; the skill's own name is what a person calls it.
        skills = Counter()
        for name, count in list(agent["skills"].items()) + list(slash.items()):
            if name not in BUILT_IN:
                skills[name.rsplit(":", 1)[-1]] += count
        summary["skills"] = [[name, count] for name, count in skills.most_common(5)]
        summary["tools"] = [[server, tool, count] for (server, tool), count in agent["tools"].most_common(5)]
        summary["agent_kinds"] = [[kind, count] for kind, count in agent["agent_kinds"].most_common(6)]
        summary["folders"] = [[folder, len(human["folder_sessions"][folder]), count]
                              for folder, count in human["folder_prompts"].most_common(5)]
        summary["words"] = {"cloud": words["cloud"], "phrases": words["phrases"]}
    names = bool(summary.get("skills") or summary.get("tools") or summary.get("agent_kinds") or summary.get("folders"))
    summary["method_notes"] = story.method_notes(
        summary["read"], (len(human["sessions"]), covered, share, driven),
        bool(summary.get("words", {}).get("cloud")), names, bool(learned))
    return summary
