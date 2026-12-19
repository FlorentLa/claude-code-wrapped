#!/usr/bin/env python3
"""Count a year and print the summary, one field per line, for a look before the slides are drawn.

Usage: print_summary.py [--year 2026] [--claude-home DIR] [--save FILE]
"""
import argparse
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin", "skills", "recap",
                                "scripts"))

from wrapped.collect import collect  # noqa: E402
from wrapped.history import own, read_history  # noqa: E402
from wrapped.memory import learned  # noqa: E402
from wrapped.reader import claude_home  # noqa: E402
from wrapped.summarise import summarise  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=dt.date.today().year)
    parser.add_argument("--claude-home")
    parser.add_argument("--save")
    args = parser.parse_args()
    home = claude_home(args.claude_home)
    agent, read = collect(home, args.year)
    entries, driven = own(read_history(home, args.year), set(read["sessions_on_disk"]), home)
    summary = summarise(args.year, entries, driven, agent, read, learned(home, args.year))
    if args.save:
        with open(args.save, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=1)
    for key, value in summary.items():
        if key not in ("week_grid", "method_notes"):
            print("%s = %s" % (key, json.dumps(value)[:900]))
