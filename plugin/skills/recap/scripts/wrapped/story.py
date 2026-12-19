"""The sentences built from counts: habits, one line for the year, how it began, and the notes on method."""
import calendar

from .tables import ACTIONS, GAP_MIN, QUARTERS, TITLES, WEEKDAYS, quarter_of
from .words import MIN_PROMPTS


def habits(human, prompts):
    """When a person types: the quarter of the day and the weekday they favour, and their weekends."""
    if not prompts:
        return []
    quarter, in_quarter = human["quarters"].most_common(1)[0]
    weekday, on_weekday = human["weekdays"].most_common(1)[0]
    weekend = human["weekdays"][5] + human["weekdays"][6]
    return ["%s: %d%% of your prompts" % (name, round(100.0 * count / prompts))
            for name, count in ((QUARTERS[quarter], in_quarter), (WEEKDAYS[weekday] + "s", on_weekday),
                                ("Weekends", weekend))]


def one_line(title, actions, weekday, hour):
    """The year in a line: the title, the action of its group done most, the favourite weekday and quarter."""
    noun = TITLES[title][0].split(" ", 1)[1].lower()
    line = ("An " if noun[0] in "aeiou" else "A ") + noun + " at heart"
    count, action = max((actions.get(action, 0), action) for action in TITLES[title][2])
    if count:
        label = ACTIONS[action]
        line += ": {:,} {}".format(count, label[0].lower() + label[1:])
    if weekday is not None and hour is not None:
        line += ", mostly on %s %s" % (WEEKDAYS[weekday], QUARTERS[quarter_of(hour)].lower())
    return line + "."


def opening_line(first_day, months):
    """What the prompt history says about its first month and its fullest one."""
    if not months:
        return ""
    first = min(months)
    name = calendar.month_name[int(first[5:])]
    if first_day and "%04d-%02d" % (first_day // 10000, first_day // 100 % 100) == first:
        line = "It began in {}, with {:,} prompts.".format(name, months[first])
    else:
        line = "The prompt history begins in {}, with {:,} prompts that month.".format(name, months[first])
    fullest = max(months, key=lambda month: (months[month], month))
    if fullest != first:
        line += " {} was the fullest month: {:,} prompts.".format(calendar.month_name[int(fullest[5:])], months[fullest])
    return line


def method_notes(read, coverage, has_words, has_names, has_learned):
    sessions, covered, share, driven = coverage
    notes = [
        "This page was computed on your machine from two sources Claude Code stores there: the history of the "
        "prompt box and the transcripts of your sessions. No network connection was opened.",
        "The prompt history spans the whole year. It gives your prompts, sessions, active days, hours in "
        "conversation, your week and your day. Slash commands and shell lines entered at the prompt are not prompts.",
    ]
    floor = ("The transcripts give all that Claude did: tool calls, tokens, hours worked, agents, what was "
             "shipped, and your title.")
    if covered < sessions:
        floor += (" Claude Code deletes old transcripts. Only %d of your %d sessions still have theirs, covering "
                  "%d%% of your prompts, so read these numbers as a minimum for the year." % (covered, sessions, share))
    notes.append(floor)
    if driven:
        notes.append("%d recent sessions appear in the prompt history without a transcript. A script or an agent "
                     "ran them and deleted it, so no number includes them." % driven)
    notes.append("Hours are sums of short gaps. A gap under %d minutes between two of your prompts counts as "
                 "conversation, and a gap under %d minutes between two steps of one agent counts as work by Claude. "
                 "Longer gaps count as nothing, and waiting for you is not work. Hours in conversation say nothing "
                 "about your working hours. Agents working at once is the most agents found at work in the same "
                 "minute." % (GAP_MIN, GAP_MIN))
    notes.append("A reply's tokens are counted a single time. Lines written add up whole files written and the "
                 "new text of edits, so it is not a net figure. A commit, a merge request or an issue counts when "
                 "the call creating it succeeded. The day that stood out is the one with the most tool calls. The "
                 "longest stretch is the longest run of one agent with no wait above a minute for a prompt and no "
                 "gap above %d minutes between steps." % GAP_MIN)
    notes.append("Your title: each kind of action carries a weight, from 1 for a look at a file to 10 for work "
                 "handed to another agent. Actions are grouped under %d titles and the heaviest group wins."
                 % len(TITLES))
    if has_words:
        notes.append("Words, sayings and the word of each month are taken from prompts you typed, once pasted "
                     "text, code, links and paths are removed, and only if at least %d prompts contain them. "
                     "Check those slides before forwarding this page." % MIN_PROMPTS)
    if has_names:
        notes.append("The names of skills, tools, agents and project folders (never a path) appear on slides and not on the card. "
                     "Running again with --counts-only gives a page with none of them and none of your words.")
    if has_learned:
        notes.append("What Claude learned is the number of notes added this year to Claude Code's memory, by "
                     "kind. The notes themselves are not read.")
    notes.append("%s transcripts read, %s GB, %s seconds." % (
        "{:,}".format(read["files"]), read["gigabytes"], read["seconds"]))
    return notes
