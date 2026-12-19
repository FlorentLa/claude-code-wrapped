"""Write the offline booklet and its printable share card."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugin/skills/recap/scripts"))
from wrapped.brand import find_art
from wrapped.page import render


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--name")
    parser.add_argument("--no-art", action="store_true", help="draw without Claude Code's logo and mascot")
    args = parser.parse_args()
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    html, card = render(summary, name=args.name, art=None if args.no_art else find_art())
    args.out.mkdir(parents=True, exist_ok=True)
    for filename, content in (("page.html", html), ("card.svg", card)):
        path = args.out / filename
        path.write_text(content, encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()

