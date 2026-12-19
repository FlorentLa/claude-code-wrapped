#!/usr/bin/env python3
"""Spike: the values of the small scalar fields that say who wrote a row and what it measures.

Prints counts of short scalar values only (no message text). Usage: special.py [claude home] [files]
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

FIELDS = {
    "user": ("promptSource", "origin", "turnOrigin", "rowSource", "sessionKind", "entrypoint", "userType",
             "permissionMode", "turnPosition"),
    "assistant": ("madeBy", "effort", "sessionKind", "requestedModel", "attributionSkill", "attributionPlugin",
                  "attributionMcpServer", "attributionAgent", "isApiErrorMessage"),
    "system": ("subtype", "level", "stopReason", "trigger"),
}
SHAPES = ("cost-state", "pr-link", "tools-used", "call-started", "agent-name", "agent-setting", "queue-operation",
          "api-request", "worktree-state", "mode", "custom-title", "last-prompt", "relocated")
values = collections.defaultdict(collections.Counter)
shapes = {}
models = collections.Counter()
for path in files[::step]:
    with open(path, "rb") as fh:
        for line in fh:
            if len(line) > 200000:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            kind = row.get("type") if isinstance(row, dict) else None
            for field in FIELDS.get(kind, ()):
                value = row.get(field)
                if isinstance(value, dict):
                    value = "dict:" + ",".join(sorted(value)[:8])
                if value is not None:
                    values["%s.%s" % (kind, field)][str(value)[:60]] += 1
            if kind == "assistant":
                models[str((row.get("message") or {}).get("model"))] += 1
            if kind in SHAPES and kind not in shapes:
                shapes[kind] = {k: (type(v).__name__ + (":" + ",".join(sorted(v)[:12]) if isinstance(v, dict) else
                                                        ":" + str(v)[:40] if isinstance(v, (int, float, bool)) else ""))
                                for k, v in row.items()}

for key in sorted(values):
    print(key, values[key].most_common(12))
print("models", models.most_common())
for kind in SHAPES:
    print(kind, json.dumps(shapes.get(kind)))
