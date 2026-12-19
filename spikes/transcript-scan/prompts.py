#!/usr/bin/env python3
"""Spike: which user rows a person typed, and what the side rows (lanes, merge requests, turns) hold.

Prints counts by the fields that say where a row came from, and the opening tag of rows that
start with one. No message text is printed. Usage: prompts.py [claude home]
"""
import collections
import glob
import json
import multiprocessing
import os
import re
import sys

SKIP_META = (b"api-request", b"file-history", b"attachment")


def opening(content):
    if isinstance(content, list):
        return "list:" + "+".join(sorted({str(b.get("type")) for b in content if isinstance(b, dict)}))
    text = (content or "").lstrip()
    if text.startswith("<"):
        return re.split(r"[\s>]", text, 1)[0][:30]
    if text.startswith("["):
        return " ".join(text.split()[:2])[:30]
    return "text"


def scan(path):
    out = collections.Counter()
    side = "/subagents/" in path or "/workflows/" in path
    with open(path, "rb") as fh:
        for line in fh:
            if line.startswith(b'{"type":"'):
                kind = line[9:line.index(b'"', 9)]
                if kind.startswith(SKIP_META):
                    continue
            elif b'"type":"tool_result"' in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            kind = row.get("type")
            if kind == "user":
                origin = row.get("origin")
                key = ("side" if side or row.get("isSidechain") or row.get("agentId") else "main",
                       "meta" if row.get("isMeta") else "compact" if row.get("isCompactSummary") else "",
                       str(row.get("promptSource")), str(row.get("turnOrigin")),
                       str(origin.get("kind")) if isinstance(origin, dict) else "",
                       opening((row.get("message") or {}).get("content")))
                out["user|" + "|".join(key)] += 1
            elif kind == "system":
                out["system|%s|%s" % (row.get("subtype"), "side" if side else "main")] += 1
            elif kind == "agent-name":
                out["agent-name|" + str(row.get("agentName"))[:40]] += 1
            elif kind == "pr-link":
                out["pr-link|" + str(row.get("prUrl"))[:120]] += 1
            elif kind == "call-started":
                out["call-started|" + str(row.get("name"))] += 1
            elif kind == "assistant":
                for block in (row.get("message") or {}).get("content") or ():
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        name, inp = block.get("name"), block.get("input") or {}
                        if name in ("Agent", "Task"):
                            out["agent|%s|%s|%s" % (inp.get("subagent_type"), "named" if inp.get("name") else "",
                                                    "bg" if inp.get("run_in_background") else "")] += 1
                        elif name == "Skill":
                            out["skill|" + str(inp.get("skill"))] += 1
                        if not str(name).startswith("mcp__"):
                            out["tool|" + str(name)] += 1
    return out


if __name__ == "__main__":
    home = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/.claude")
    files = sorted(glob.glob(os.path.join(home, "projects", "**", "*.jsonl"), recursive=True),
                   key=os.path.getsize, reverse=True)
    total = collections.Counter()
    for part in multiprocessing.Pool().imap_unordered(scan, files, chunksize=1):
        total.update(part)
    groups = collections.defaultdict(list)
    for key, count in total.items():
        groups[key.split("|", 1)[0]].append((count, key.split("|", 1)[1]))
    for group in sorted(groups):
        rows = sorted(groups[group], reverse=True)
        print("== %s: %d kinds, %d rows" % (group, len(rows), sum(c for c, _k in rows)))
        for count, key in rows[:45 if group in ("user", "tool") else 14]:
            print("   %8d  %s" % (count, key))
