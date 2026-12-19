"""Build a small Claude Code folder with known contents, for the tests."""
import calendar
import json
import os
import sys
import time
import uuid

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "plugin", "skills", "recap", "scripts"))
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

# The tests name hours of the day, so they must not depend on the zone of the machine they run on.
os.environ["TZ"] = "UTC"
time.tzset()

PROJECT = "-work-orbit-planner"


def at(day, clock="10:00:00"):
    """A transcript timestamp in 2026: at("07-15", "10:05:00")."""
    return "2026-%sT%s.000Z" % (day, clock)


def seconds(stamp):
    return calendar.timegm(time.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S"))


class Home:
    """A Claude Code folder under `root`: a prompt history and transcripts, written row by row."""

    def __init__(self, root):
        self.root = root
        self.count = 0
        os.makedirs(os.path.join(root, "projects", PROJECT), exist_ok=True)

    def _id(self):
        self.count += 1
        return str(uuid.UUID(int=self.count << 64))

    def _write(self, session, side, row):
        folder = os.path.join(self.root, "projects", PROJECT)
        path = os.path.join(folder, session + ".jsonl")
        if side:
            folder = os.path.join(folder, session, "subagents")
            path = os.path.join(folder, "agent-%s.jsonl" % side)
        os.makedirs(folder, exist_ok=True)
        with open(path, "a") as fh:
            fh.write(json.dumps(row, separators=(",", ":")) + "\n")
        return row

    def typed(self, stamp, session, text, project="/work/orbit-planner"):
        """An entry of the prompt box history."""
        with open(os.path.join(self.root, "history.jsonl"), "a") as fh:
            fh.write(json.dumps({"display": text, "pastedContents": {}, "timestamp": seconds(stamp) * 1000,
                                 "project": project, "sessionId": session}) + "\n")

    def user(self, session, stamp, text, side=None, **more):
        row = {"parentUuid": None, "isSidechain": bool(side), "type": "user",
               "message": {"role": "user", "content": text}, "uuid": self._id(), "timestamp": stamp}
        row.update(more)
        return self._write(session, side, row)

    def reply(self, session, stamp, blocks, side=None, message="msg_1", usage=None, model="claude-fable-5-2", uid=None):
        """One row of a reply. A reply split over several rows repeats `message` and `usage`."""
        row = {"parentUuid": None, "isSidechain": bool(side),
               "message": {"model": model, "id": message, "type": "message", "role": "assistant", "content": blocks,
                           "usage": usage or {}},
               "type": "assistant", "uuid": uid or self._id(), "timestamp": stamp}
        return self._write(session, side, row)

    def result(self, session, stamp, call, text="ok", failed=False, side=None):
        block = {"tool_use_id": call, "type": "tool_result", "content": text}
        if failed:
            block["is_error"] = True
        row = {"parentUuid": None, "isSidechain": bool(side), "type": "user",
               "message": {"role": "user", "content": [block]}, "uuid": self._id(), "timestamp": stamp,
               "toolUseResult": {"stdout": text}}
        return self._write(session, side, row)

    def system(self, session, stamp, subtype):
        return self._write(session, None, {"parentUuid": None, "isSidechain": False, "type": "system",
                                           "subtype": subtype, "uuid": self._id(), "timestamp": stamp})


def tool(kind, call, **inp):
    """A tool call block; `kind` is the tool's name, so an input may itself be called name."""
    return {"type": "tool_use", "id": call, "name": kind, "input": inp}
