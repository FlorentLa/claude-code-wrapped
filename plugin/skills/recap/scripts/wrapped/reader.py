"""Find Claude Code's transcripts and read their rows without parsing what is never counted.

Tool results, request records and attachments are four fifths of the bytes on disk and none of
them is counted, so their lines are recognised by a byte test and never parsed.
"""
import glob
import json
import os
import re

# Inside a JSON string the quotes are escaped, so these byte strings only match JSON structure.
_TOOL_RESULT = b'"type":"tool_result"'
_FAILED = b'"is_error":true'
_TOOL_USE_ID = re.compile(rb'"tool_use_id":"([^"]+)"')
_SKIPPED_KINDS = (b'{"type":"api-request', b'{"type":"file-history', b'{"type":"attachment')
_ATTACHMENT = b',"attachment":{'


def claude_home(arg=None):
    return os.path.expanduser(arg or os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude")


def transcripts(home):
    """Every transcript under the home, largest first so parallel readers finish together."""
    root = os.path.join(home, "projects")
    main = glob.glob(os.path.join(root, "*", "*.jsonl"))
    side = glob.glob(os.path.join(root, "*", "*", "subagents", "**", "agent-*.jsonl"), recursive=True)
    return sorted(main + side, key=lambda p: (-os.path.getsize(p), p))


def is_side(path):
    """True for the transcript of a subagent, False for a session's own."""
    return os.sep + "subagents" + os.sep in path


def session_of(path):
    """The id of the session a transcript belongs to."""
    if is_side(path):
        return os.path.basename(path.split(os.sep + "subagents" + os.sep)[0])
    return os.path.basename(path)[:-len(".jsonl")]


def rows(path, failed):
    """Yield the rows of a transcript as dicts. The ids of tool calls that failed go into `failed`."""
    try:
        fh = open(path, "rb")
    except OSError:
        return
    with fh:
        for line in fh:
            if line.startswith(_SKIPPED_KINDS) or _ATTACHMENT in line[:120]:
                continue
            if _TOOL_RESULT in line:
                if _FAILED in line:
                    found = _TOOL_USE_ID.search(line)
                    if found:
                        failed.add(found.group(1).decode("ascii", "replace"))
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                yield row
