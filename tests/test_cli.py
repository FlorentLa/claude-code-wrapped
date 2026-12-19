"""The command from end to end: three files, four lines, and nothing private in any of them."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

from home import SCRIPTS
from test_summary import a_year

COMMAND = os.path.join(SCRIPTS, "claude_wrapped.py")


class CommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = os.path.join(self.tmp.name, "claude")
        self.out = os.path.join(self.tmp.name, "out")

    def run_command(self, *more):
        # HOME points at the empty folder so the pictures of an editor extension on this machine stay out.
        env = dict(os.environ, HOME=self.tmp.name, TZ="UTC")
        return subprocess.run([sys.executable, COMMAND, "--claude-home", self.home, "--out-dir", self.out,
                               "--year", "2026"] + list(more), capture_output=True, text=True, env=env)

    def test_it_writes_the_slides_the_card_and_the_counts_and_names_the_title(self):
        a_year(self.home)
        done = self.run_command("--name", "Alex")
        self.assertEqual(done.returncode, 0, done.stderr)
        lines = dict(line.split(": ", 1) for line in done.stdout.strip().splitlines())
        self.assertEqual(sorted(lines), ["Card", "Numbers", "Page", "Title"])
        page = open(lines["Page"], encoding="utf-8").read()
        card = open(lines["Card"], encoding="utf-8").read()
        counts = json.load(open(lines["Numbers"], encoding="utf-8"))
        self.assertIn("Alex, your", page)
        self.assertIn(lines["Title"], card)
        self.assertEqual(counts["counts"]["prompts"], 48)
        self.assertEqual(counts["title"]["name"], lines["Title"])
        for text in (page, card, json.dumps(counts)):
            for leaked in ("/work", "private_name", "--secret-flag", "ship it", "release-train"):
                self.assertNotIn(leaked, text)

    def test_counts_only_leaves_the_words_and_the_names_out_of_the_page(self):
        a_year(self.home)
        self.assertEqual(self.run_command("--counts-only").returncode, 0)
        page = open(os.path.join(self.out, "claude-wrapped-2026.html"), encoding="utf-8").read()
        for leaked in ("ledger", "orbit-planner", "field-notes", "changelog"):
            self.assertNotIn(leaked, page)

    def test_it_says_so_when_there_is_nothing_to_count(self):
        os.makedirs(os.path.join(self.home, "projects"))
        done = self.run_command()
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("Nothing to show for 2026", done.stderr)
        missing = subprocess.run([sys.executable, COMMAND, "--claude-home", os.path.join(self.tmp.name, "nowhere")],
                                 capture_output=True, text=True)
        self.assertIn("is not Claude Code's folder", missing.stderr)


if __name__ == "__main__":
    unittest.main()
