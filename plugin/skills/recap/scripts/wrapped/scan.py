"""Count what Claude did in one transcript. The result is a plain dict that can be merged."""
import collections
import datetime as dt
import time

from . import classify
from .reader import is_side, rows
from .tables import COMMAND_ACTION, GAP_MIN, quarter_of

_USAGE = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
TOKEN_KINDS = ("input", "output", "cache_read", "cache_write")
_UTC = dt.timezone.utc
# An agent that waited longer than this for its next prompt took a pause.
_PAUSE = 60


_COUNTERS = ("n", "day_tools", "day_actions", "quarter_actions", "cmds", "tools", "skills", "agent_kinds",
             "models", "day_tokens", "minutes")


def new_part():
    part = {key: collections.Counter() for key in _COUNTERS}
    part.update(files=set(), named=set(), uuids=[], longest_stretch=0.0, first_day=None)
    return part


def merge(total, part):
    for key, value in part.items():
        if isinstance(value, collections.Counter):
            total[key].update(value)
        elif isinstance(value, set):
            total[key] |= value
        elif key == "longest_stretch":
            total[key] = max(total[key], value)
        elif key == "first_day" and value is not None:
            total[key] = value if total[key] is None else min(total[key], value)


def epoch(stamp):
    """Seconds since 1970 of a transcript timestamp such as 2026-12-18T13:55:49.886Z, or None."""
    try:
        return dt.datetime.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=_UTC).timestamp()
    except (TypeError, ValueError):
        return None


def row_id(row):
    """A row's uuid as a 64-bit number, small enough to send between processes by the million."""
    try:
        return int(row["uuid"].replace("-", "")[:16], 16)
    except (KeyError, AttributeError, ValueError):
        return None


class Stream:
    """One agent's rows in time order: the hours it worked and the longest stretch without a pause.

    Work is the time between two rows when the later one is a step of the agent and they are less
    than GAP_MIN apart. Waiting for a prompt is not work.
    """

    def __init__(self):
        self.last = None
        self.stretch = 0.0
        self.minutes = set()

    def prompt(self, when):
        if self.last is not None and when - self.last > _PAUSE:
            self.stretch = 0.0
        self.last = when

    def step(self, when, part):
        gap = when - self.last if self.last is not None else None
        if gap is not None and 0 <= gap <= GAP_MIN * 60:
            part["n"]["work_seconds"] += gap
            self.stretch += gap
            self.minutes.update(range(int(self.last // 60), int(when // 60) + 1))
            part["longest_stretch"] = max(part["longest_stretch"], self.stretch)
        else:
            self.stretch = 0.0
        self.last = when


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _tool_call(part, block, day, hour, shipped):
    """Count one tool call: the action it is, what a slide may name of it, what it ships if it succeeds."""
    name = str(block.get("name") or "")
    given = _mapping(block.get("input"))
    tool = name.lower()
    pieces = name.split("__", 2)
    part["n"]["tool_calls"] += 1
    part["day_tools"][day] += 1
    if tool == "bash":
        ran = classify.program(str(given.get("command") or ""))
        part["cmds"][ran] += 1
        action = COMMAND_ACTION.get(ran)
    elif tool in classify.FILE_WRITES:
        path = str(given.get("file_path") or given.get("notebook_path") or "")
        if path:
            part["files"].add(path)
        part["n"]["lines_written"] += classify.lines_written(tool, given)
        action = classify.write_action(tool, path)
    elif len(pieces) == 3 and pieces[0].lower() == "mcp":
        part["tools"][(pieces[1], pieces[2])] += 1
        action = classify.mcp_action(pieces[1], pieces[2])
    else:
        action = classify.TOOL_ACTION.get(tool)
        if action == "agent":
            part["agent_kinds"][str(given.get("subagent_type") or "general-purpose")] += 1
            if given.get("name"):
                part["named"].add(str(given["name"]))
        elif action == "skill" and given.get("skill"):
            part["skills"][str(given["skill"])] += 1
    ships = classify.shipped(name, given)
    if ships:
        shipped.append((ships, block.get("id")))
    if action:
        part["day_actions"][(day, action)] += 1
        part["quarter_actions"][(quarter_of(hour), action)] += 1


def _interrupted(content):
    if isinstance(content, list):
        content = next((b.get("text") for b in content if isinstance(b, dict) and b.get("type") == "text"), "")
    return isinstance(content, str) and content.startswith("[Request interrupted")


def scan_file(task):
    """Count one transcript. task = (path, year, row ids to leave out or None)."""
    path, year, skip = task
    part = new_part()
    side = is_side(path)
    failed, shipped, usage, streams = set(), [], {}, {}
    for row in rows(path, failed):
        kind = row.get("type")
        if kind not in ("assistant", "user", "system"):
            continue
        when = epoch(row.get("timestamp"))
        if when is None:
            continue
        local = time.localtime(when)
        if local.tm_year != year:
            continue
        uid = row_id(row)
        if uid is not None:
            if skip and uid in skip:
                continue
            part["uuids"].append(uid)
        if kind == "system":
            if row.get("subtype") == "compact_boundary":
                part["n"]["compactions"] += 1
            continue
        day = local.tm_year * 10000 + local.tm_mon * 100 + local.tm_mday
        if part["first_day"] is None or day < part["first_day"]:
            part["first_day"] = day
        stream = streams.get(row.get("agentId") or "")
        if stream is None:
            stream = streams[row.get("agentId") or ""] = Stream()
        message = _mapping(row.get("message"))
        content = message.get("content")
        if kind == "user":
            stream.prompt(when)
            if not side and not row.get("agentId") and _interrupted(content):
                part["n"]["interruptions"] += 1
            continue
        stream.step(when, part)
        ident = message.get("id") or row.get("uuid")
        seen = usage.get(ident)
        if seen is None:
            seen = usage[ident] = [0, 0, 0, 0, day]
            model = message.get("model")
            if isinstance(model, str) and model and not model.startswith("<"):
                part["models"][model] += 1
        reported = _mapping(message.get("usage"))
        for index, field in enumerate(_USAGE):  # the rows of one reply repeat its usage: count it once
            value = reported.get(field)
            if isinstance(value, (int, float)) and value > seen[index]:
                seen[index] = value
        for block in content if isinstance(content, list) else ():
            if isinstance(block, dict) and block.get("type") == "tool_use":
                _tool_call(part, block, day, local.tm_hour, shipped)
    for kind, call in shipped:  # a commit or a merge request that failed shipped nothing
        if call not in failed:
            part["n"][kind] += 1
    for seen in usage.values():
        for index, field in enumerate(TOKEN_KINDS):
            part["day_tokens"][(seen[4], field)] += seen[index]
    for stream in streams.values():
        part["minutes"].update(stream.minutes)
    return part
