#!/usr/bin/env python3
"""Spike: what a Claude Code transcript row looks like, without printing any content.

Prints, for a sample of transcripts, the row types, the keys of each type, the block types
inside a message and the size of the lines. Usage: shape.py [claude home] [files to sample]
"""
import collections
import glob
import json
import os
import sys

home = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/.claude")
sample = int(sys.argv[2]) if len(sys.argv) > 2 else 60

files = sorted(glob.glob(os.path.join(home, "projects", "**", "*.jsonl"), recursive=True), key=os.path.getmtime)
step = max(1, len(files) // sample)
types = collections.Counter()
keys = collections.defaultdict(collections.Counter)
blocks = collections.Counter()
big = collections.Counter()
bytes_by = collections.Counter()
usage_keys = collections.Counter()
flags = collections.Counter()
for path in files[::step]:
    with open(path, "rb") as fh:
        for line in fh:
            try:
                row = json.loads(line)
            except ValueError:
                types["(unreadable)"] += 1
                continue
            if not isinstance(row, dict):
                continue
            kind = str(row.get("type"))
            types[kind] += 1
            bytes_by[kind] += len(line)
            if len(line) > 100000:
                big[kind] += 1
            for key in row:
                keys[kind][key] += 1
            for flag in ("isSidechain", "isMeta", "isCompactSummary", "toolUseResult", "agentId", "teamName",
                         "userType", "entrypoint", "permissionMode"):
                if row.get(flag):
                    flags["%s.%s" % (kind, flag)] += 1
            message = row.get("message")
            if isinstance(message, dict):
                for key in (message.get("usage") or {}):
                    usage_keys[key] += 1
                content = message.get("content")
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict):
                            blocks["%s.%s" % (kind, block.get("type"))] += 1
                elif isinstance(content, str):
                    blocks["%s.(string)" % kind] += 1

print("files sampled", len(files[::step]), "of", len(files))
print("row types", types.most_common())
print("megabytes by type", {k: round(v / 1e6, 1) for k, v in bytes_by.most_common()})
print("lines over 100 kB by type", big.most_common())
for kind in ("user", "assistant", "system", "summary"):
    print(kind, "keys", [k for k, _n in keys[kind].most_common(40)])
print("blocks", blocks.most_common())
print("usage keys", usage_keys.most_common())
print("flags", flags.most_common())
