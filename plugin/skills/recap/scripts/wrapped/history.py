"""Read what the person typed, from the history Claude Code keeps for the prompt box.

The history holds every entry of the prompt box for the whole year, with its time, session and
folder. Transcripts are deleted after a while and also hold prompts written by agents, so the
history is the only complete record of what a person typed.
"""
import collections
import json
import os
import re
import time

_WORKTREE = re.compile(r"[/\\]\.claude[/\\]worktrees[/\\].*$")
_COMMAND = re.compile(r"^/([A-Za-z0-9_:.-]+)")
DEFAULT_RETENTION_DAYS = 30

# Commands of Claude Code itself; every other slash command is a skill or a command the person added.
BUILT_IN = frozenset("""add-dir agents background bashes bg bug clear compact config context cost doctor effort
exit export fast feedback help hooks ide init install-github-app login logout mcp memory model output-style
permissions plugin pr-comments privacy-settings quit release-notes reload-plugins rename resume rewind sandbox
security-review stats status statusline tasks terminal-setup theme todos upgrade usage vim workflows""".split())

# command is the name of a slash command, or None for a prompt.
Entry = collections.namedtuple("Entry", "when local session place text command")


def place_of(folder):
    """The name of a project folder, without its path. A worktree counts as its repository."""
    if not isinstance(folder, str) or not folder.strip():
        return None
    return re.split(r"[/\\]", _WORKTREE.sub("", folder).rstrip("/\\"))[-1] or None


def read_history(home, year):
    """The entries of the prompt box in a year, oldest first."""
    entries = []
    try:
        fh = open(os.path.join(home, "history.jsonl"), errors="replace")
    except OSError:
        return entries
    with fh:
        for line in fh:
            try:
                row = json.loads(line)
                when = row["timestamp"] / 1000.0
            except (ValueError, KeyError, TypeError):
                continue
            local = time.localtime(when)
            text = row.get("display")
            if local.tm_year != year or not isinstance(text, str) or not text.strip():
                continue
            if text.startswith("!"):  # a shell command typed at the prompt is not a prompt
                continue
            command = _COMMAND.match(text)
            entries.append(Entry(when, local, str(row.get("sessionId") or ""), place_of(row.get("project")),
                                 text, command.group(1) if command else None))
    entries.sort(key=lambda e: e.when)
    return entries


def retention_days(home):
    """How long Claude Code keeps a transcript, from its settings."""
    try:
        with open(os.path.join(home, "settings.json"), errors="replace") as fh:
            days = json.load(fh).get("cleanupPeriodDays")
    except (OSError, ValueError, AttributeError):
        days = None
    return days if isinstance(days, (int, float)) and days > 0 else DEFAULT_RETENTION_DAYS


def own(entries, on_disk, home, now=None):
    """Leave out the sessions a script or an agent drove. Returns the entries kept and the sessions left out.

    Claude Code keeps a session's transcript for the retention period. A session younger than that
    with no transcript had it removed on purpose, which is what a scripted run does when it ends.
    """
    horizon = (now or time.time()) - retention_days(home) * 86400
    last = {}
    for entry in entries:
        last[entry.session] = entry.when
    driven = {session for session, when in last.items() if when >= horizon and session not in on_disk}
    return [e for e in entries if e.session not in driven], len(driven)
