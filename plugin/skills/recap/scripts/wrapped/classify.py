"""What one tool call is: the program a command runs, the action it counts as, what it ships."""
import re

from .tables import COMMAND_ACTION, OWN_SCRIPTS, PLUMBING

# A file with one of these endings is writing, not code.
WRITING = (".md", ".markdown", ".txt", ".rst", ".adoc", ".org", ".tex")
MEMORY_NOTE = re.compile(r"[/\\]\.claude[/\\]projects[/\\][^/\\]+[/\\]memory[/\\]")

# Claude Code's own tools, by lower-case name.
TOOL_ACTION = {
    "read": "read", "notebookread": "read",
    "grep": "find", "glob": "find", "ls": "find",
    "webfetch": "lookup", "websearch": "lookup",
    "agent": "agent", "task": "agent", "workflow": "workflow", "croncreate": "schedule",
    "sendmessage": "relay",
    "monitor": "watch", "schedulewakeup": "watch", "taskoutput": "watch", "bashoutput": "watch",
    "skill": "skill", "exitplanmode": "plan",
}
FILE_WRITES = {"edit": "edit", "multiedit": "edit", "notebookedit": "edit", "write": "create"}

# An MCP tool is recognised by what the names of its server and of the tool say. First match wins.
MCP_RULES = tuple((re.compile(pattern), action) for action, pattern in (
    ("review", r"merge_request|pull_request|code_?review"),
    ("pipeline", r"pipeline|workflow_run|deployment|job_log|(?:list|retry|play|cancel)_job"),
    ("issue", r"issue|ticket|jira|linear|asana"),
    ("chat", r"slack|teams|discord|mail|outlook|calendar"),
    ("doc", r"wiki|confluence|notion|sharepoint|quip|gdoc|workdocs"),
    ("browse", r"playwright|chrome|browser|puppeteer"),
    ("lookup", r"web_?search|web_?fetch|fetch_url|aws-knowledge"),
    ("show", r"artifact"),
))

# What a command line starts with before the command itself.
_PREFIX = re.compile(r"^(?:[A-Za-z_][A-Za-z0-9_]*=(?:\"[^\"]*\"|'[^']*'|\S*)\s+|"
                     r"(?:sudo|time|nohup|command|exec|rtk(?:\s+proxy)?|caffeinate(?:\s+-\w+)*)\s+|"
                     r"timeout\s+\S+\s+|cd\s+(?:\"[^\"]*\"|'[^']*'|\S+)\s*(?:&&|;)\s*)+")
_ALIAS = {"python3": "python", "pip3": "pip", "nodejs": "node", "docker-compose": "docker", "gmake": "make"}
_SCRIPT_ENDINGS = (".py", ".sh", ".js", ".ts", ".rb", ".pl")
_SEGMENT = r"(?:^|&&|\|\||;|\n|\|)\s*(?:[A-Za-z_]\w*=\S*\s+|rtk\s+(?:proxy\s+)?)*"
# git, then its own options (-C folder, -c key=value, --no-pager), then the subcommand.
_GIT = r"git(?:\s+(?:-[Cc]\s+(?:\"[^\"]*\"|'[^']*'|\S+)|--[\w-]+(?:=\S+)?))*\s+"
COMMIT = re.compile(_SEGMENT + _GIT + r"commit\b")
MERGE_REQUEST_CMD = re.compile(_SEGMENT + r"(?:gh\s+pr\s+create|glab\s+mr\s+create)\b")
ISSUE_CMD = re.compile(_SEGMENT + r"(?:gh|glab)\s+issue\s+create\b")


def program(command):
    """The program a shell command runs first, as a slide may name it."""
    words = _PREFIX.sub("", command.strip()).split(None, 1)
    token = words[0] if words else ""
    name = token.rsplit("/", 1)[-1]
    name = _ALIAS.get(name, re.sub(r"^(python|pip|node|ruby)[\d.]+$", r"\1", name))
    if name in COMMAND_ACTION or name in PLUMBING:
        return name
    return OWN_SCRIPTS if "/" in token or name.endswith(_SCRIPT_ENDINGS) else "other"


def write_action(tool, path):
    """What a file write counts as: a memory note, a note, a new file or an edit."""
    if MEMORY_NOTE.search(path):
        return "memory"
    return "note" if path.lower().endswith(WRITING) else FILE_WRITES[tool]


def lines_written(tool, inp):
    """Lines a file write puts on disk: the whole file for a write, the new text for an edit."""
    if tool == "write":
        texts = [inp.get("content")]
    elif tool == "multiedit":
        texts = [e.get("new_string") for e in inp.get("edits") or () if isinstance(e, dict)]
    else:
        texts = [inp.get("new_string") or inp.get("new_source")]
    return sum(t.count("\n") + 1 for t in texts if isinstance(t, str) and t)


def mcp_action(server, tool):
    """The action an MCP tool counts as; None for a tool that is not counted."""
    name = (server + "/" + tool).lower()
    return next((action for rule, action in MCP_RULES if rule.search(name)), None)


def shipped(name, inp):
    """What a tool call ships if it succeeds: "commits", "merge_requests", "issues" or None."""
    low = name.lower()
    if low == "bash":
        command = inp.get("command")
        if not isinstance(command, str):
            return None
        if COMMIT.search(command):
            return "commits"
        if MERGE_REQUEST_CMD.search(command):
            return "merge_requests"
        return "issues" if ISSUE_CMD.search(command) else None
    if low.startswith("mcp__"):
        if re.search(r"__create_(merge|pull)_request$", low):
            return "merge_requests"
        if low.endswith("__create_issue"):
            return "issues"
    return None
