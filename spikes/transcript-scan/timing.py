#!/usr/bin/env python3
"""Spike: how long one pass over every transcript takes when tool results are skipped unparsed,
and how often a row is repeated across files or a message is split over several rows.

Usage: timing.py [claude home] [processes]
"""
import collections
import glob
import json
import multiprocessing
import os
import sys
import time

SKIP_META = (b"api-request", b"file-history", b"attachment")


def scan(path):
    out = collections.Counter()
    uuids, message_ids = [], collections.Counter()
    try:
        fh = open(path, "rb")
    except OSError:
        return out, uuids, message_ids
    with fh:
        for line in fh:
            out["lines"] += 1
            out["bytes"] += len(line)
            if line.startswith(b'{"type":"'):
                kind = line[9:line.index(b'"', 9)]
                if kind.startswith(SKIP_META):
                    out["skipped meta bytes"] += len(line)
                    continue
            elif b'"type":"tool_result"' in line:
                out["skipped tool result bytes"] += len(line)
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            out["parsed bytes"] += len(line)
            kind = row.get("type")
            out["row " + str(kind)] += 1
            if kind in ("user", "assistant") and row.get("uuid"):
                uuids.append(hash(row["uuid"]))
            if kind == "assistant":
                message_ids[hash((row.get("message") or {}).get("id"))] += 1
    out["assistant messages"] = len(message_ids)
    return out, uuids, message_ids


if __name__ == "__main__":
    home = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/.claude")
    procs = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    files = sorted(glob.glob(os.path.join(home, "projects", "**", "*.jsonl"), recursive=True),
                   key=os.path.getsize, reverse=True)
    start = time.time()
    total = collections.Counter()
    seen, repeated, files_with_repeats = set(), 0, 0
    if procs > 1:
        os.environ["PYTHONHASHSEED"] = "0"
        results = multiprocessing.Pool(procs).imap_unordered(scan, files, chunksize=1)
    else:
        results = map(scan, files)
    for out, uuids, _ids in results:
        total.update(out)
        again = sum(1 for u in uuids if u in seen)
        repeated += again
        files_with_repeats += 1 if again else 0
        seen.update(uuids)
    took = time.time() - start
    print("files", len(files), "processes", procs, "seconds", round(took, 1))
    for key, value in sorted(total.items()):
        print("  %-28s %s" % (key, "%.2f GB" % (value / 1e9) if "bytes" in key else value))
    print("  rows repeated across files  ", repeated, "in", files_with_repeats, "files")
