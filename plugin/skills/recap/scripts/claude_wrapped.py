#!/usr/bin/env python3
"""Claude Code Wrapped: your year with Claude Code, drawn from what is on this machine.

Input: the history of the prompt box and the session transcripts in Claude Code's folder.
Output, in ~/claude-wrapped: a page of slides (one HTML file that needs no network), the card to
share (SVG) and the counts each number comes from (JSON). No network connection is opened.

  python3 claude_wrapped.py                      the current year
  python3 claude_wrapped.py --name Alex --year 2026 --out-dir DIR
  python3 claude_wrapped.py --counts-only        a page without your words or any skill, tool, agent or folder name

Needs Python 3.8 or newer and no package.
"""
import argparse
import datetime as dt
import json
import os
import sys

from wrapped.collect import collect
from wrapped.history import own, read_history
from wrapped.memory import learned
from wrapped.reader import claude_home
from wrapped.summarise import summarise


def main():
    parser = argparse.ArgumentParser(description="Draw your Claude Code Wrapped.")
    parser.add_argument("--year", type=int, default=dt.date.today().year)
    parser.add_argument("--name", help="first name shown on the cover and the card")
    parser.add_argument("--out-dir", default=os.path.join("~", "claude-wrapped"))
    parser.add_argument("--counts-only", action="store_true",
                        help="a page to forward: none of your words, no skill, tool, agent or folder name")
    parser.add_argument("--claude-home", help="where Claude Code keeps its files (CLAUDE_CONFIG_DIR, else ~/.claude)")
    args = parser.parse_args()

    home = claude_home(args.claude_home)
    if not os.path.isdir(os.path.join(home, "projects")) and not os.path.isfile(os.path.join(home, "history.jsonl")):
        sys.exit("%s is not Claude Code's folder: it holds neither a prompt history nor transcripts" % home)
    agent, read = collect(home, args.year)
    entries, driven = own(read_history(home, args.year), set(read["sessions_on_disk"]), home)
    if not entries and not agent["n"]["tool_calls"]:
        sys.exit("Nothing to show for %d: %s holds no prompt and no transcript from that year" % (args.year, home))
    summary = summarise(args.year, entries, driven, agent, read, learned(home, args.year), args.counts_only)

    from wrapped.brand import find_art
    from wrapped.page import render
    page, card = render(summary, args.name, find_art())
    out = os.path.expanduser(args.out_dir)
    os.makedirs(out, exist_ok=True)
    written = [("Page", ".html", page), ("Card", "-card.svg", card), ("Numbers", ".json", json.dumps(summary, indent=1))]
    for label, suffix, text in written:
        if text:
            path = os.path.join(out, "claude-wrapped-%d%s" % (args.year, suffix))
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            print("%s: %s" % (label, path))
    if summary["title"]:
        print("Title: %s" % summary["title"]["name"])
    else:
        print("Title: none, because no transcript of %d is left to say what Claude did" % args.year)


if __name__ == "__main__":
    main()
