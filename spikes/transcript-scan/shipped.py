#!/usr/bin/env python3
"""Spike: how the result of a call that ships something (a merge request, an issue, a commit) reads,
so a failed call can be told from one that shipped.

Prints, for each kind, how many calls were made and how their results open. Usage: shipped.py [claude home]
"""
import collections
import glob
import json
import multiprocessing
import os
import re
import sys

WATCH = (b"create_merge_request", b"create_issue", b"git ", b"gh pr create", b"glab mr create")
ID = re.compile(rb'"tool_use_id":"([^"]+)"')


def opening(row):
    for block in (row.get("message") or {}).get("content") or ():
        if isinstance(block, dict) and block.get("type") == "tool_result":
            content = block.get("content")
            if isinstance(content, list):
                content = " ".join(str(b.get("text", "")) for b in content if isinstance(b, dict))
            text = re.sub(r"[0-9a-f]{7,40}|\d+", "N", str(content or "").strip())
            return ("is_error " if block.get("is_error") else "") + " ".join(text.split()[:3])[:40]
    return "?"


def scan(path):
    out = collections.Counter()
    calls = {}
    with open(path, "rb") as fh:
        for line in fh:
            if line.startswith(b'{"type":"'):
                continue
            if b'"type":"tool_result"' in line:
                found = ID.search(line)
                kind = calls.get(found.group(1)) if found else None
                if kind and len(line) < 2000000:
                    try:
                        out["%s -> %s" % (kind, opening(json.loads(line)))] += 1
                    except ValueError:
                        pass
                continue
            if b'"role":"assistant"' not in line[:400] or not any(w in line for w in WATCH):
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            for block in (row.get("message") or {}).get("content") or ():
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                name, inp = str(block.get("name")), block.get("input") or {}
                kind = None
                if name.endswith("create_merge_request"):
                    kind = "mr"
                elif name.endswith("create_issue"):
                    kind = "issue"
                elif name == "Bash" and re.search(r"\bgit\b[^\n;&|]*?\scommit\b", str(inp.get("command"))):
                    kind = "commit"
                if kind:
                    calls[block.get("id", "").encode()] = kind
                    out[kind + " calls"] += 1
    return out


if __name__ == "__main__":
    home = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/.claude")
    files = sorted(glob.glob(os.path.join(home, "projects", "**", "*.jsonl"), recursive=True),
                   key=os.path.getsize, reverse=True)
    total = collections.Counter()
    for part in multiprocessing.Pool().imap_unordered(scan, files, chunksize=1):
        total.update(part)
    for kind in ("mr", "issue", "commit"):
        rows = sorted(((c, k) for k, c in total.items() if k.startswith(kind + " ")), reverse=True)
        print("== %s" % kind)
        for count, key in rows[:14]:
            print("   %7d  %s" % (count, key))
