"""Count the notes Claude Code added to its memory in a year, by kind. Their text is never read."""
import collections
import glob
import os
import re
import time

_KIND = re.compile(r"^\s*type:\s*(user|feedback|project|reference)\b")


def learned(home, year):
    counts = collections.Counter()
    for path in glob.glob(os.path.join(home, "projects", "*", "memory", "*.md")):
        if os.path.basename(path) == "MEMORY.md":
            continue
        try:
            info = os.stat(path)
            born = getattr(info, "st_birthtime", info.st_mtime)
            if time.localtime(born).tm_year != year:
                continue
            with open(path, errors="replace") as fh:
                for number, line in enumerate(fh):
                    kind = _KIND.match(line)
                    if kind:
                        counts[kind.group(1)] += 1
                        break
                    if number > 12 or (number and line.strip() == "---"):
                        break
        except OSError:
            continue
    return dict(counts)
