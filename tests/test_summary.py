"""The summary the slides are drawn from: its numbers, what it leaves out, and what it never holds."""
import json
import tempfile
import unittest

from home import Home, at, seconds, tool

from wrapped.shapes import days_in_a_row, talk_hours
from wrapped.collect import collect
from wrapped.history import own, read_history
from wrapped.summarise import summarise


def a_year(root):
    """Two sessions over two months: one whose transcript is gone, one that still has it."""
    h = Home(root)
    for day in ("03-02", "03-03", "03-04"):
        for minute in range(8):
            h.typed(at(day, "09:%02d:00" % (minute * 5)), "gone", "check the ledger today", "/work/field-notes")
    for day in ("07-13", "07-14", "07-15"):
        for minute in range(8):
            h.typed(at(day, "14:%02d:00" % (minute * 5)), "kept", "how far is the tide", "/work/orbit-planner")
    h.typed(at("07-15", "15:00:00"), "kept", "/changelog the cover")
    h.typed(at("07-15", "15:01:00"), "kept", "/clear")
    h.user("kept", at("07-14", "14:00:00"), "how far is the tide")
    h.reply("kept", at("07-14", "14:00:20"),
            [tool("Bash", "c1", command="git -C /work/orbit-planner commit -m 'ship --secret-flag'"),
             tool("Write", "w1", file_path="/work/orbit-planner/src/private_name.py", content="a\nb"),
             tool("Agent", "g1", name="release-train", prompt="ship it")],
            usage={"input_tokens": 2, "output_tokens": 100, "cache_read_input_tokens": 5000,
                   "cache_creation_input_tokens": 50})
    h.user("kept", at("07-15", "14:00:00"), "again")
    h.reply("kept", at("07-15", "14:00:10"), [tool("Read", "r%d" % n, file_path="/work/a.py") for n in range(5)],
            message="msg_2")
    return h


def summary_of(root, counts_only=False):
    agent, read = collect(root, 2026, quiet=True)
    entries, driven = own(read_history(root, 2026), set(read["sessions_on_disk"]), root, now=seconds(at("07-20")))
    return summarise(2026, entries, driven, agent, read, {"feedback": 2}, counts_only)


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        a_year(self.tmp.name)
        self.summary = summary_of(self.tmp.name)

    def test_the_person_side_is_counted_from_the_history_for_the_whole_year(self):
        m = self.summary["counts"]
        self.assertEqual((m["prompts"], m["sessions"], m["active_days"], m["days_in_a_row"]), (48, 2, 6, 3))
        self.assertEqual(m["slash_commands"], 2)
        self.assertEqual(self.summary["months"], [["2026-03", 24], ["2026-07", 24]])
        self.assertEqual((self.summary["first_day"], self.summary["last_day"]), ("2026-03-02", "2026-07-15"))
        self.assertEqual(self.summary["top_hour"], 9)
        self.assertEqual(self.summary["week_grid"][0][9], 8)  # Monday 2 March, 09:00

    def test_what_claude_did_is_counted_from_the_transcripts_that_remain_and_said_to_be_a_floor(self):
        m = self.summary["counts"]
        self.assertEqual((m["tool_calls"], m["commits"], m["files_changed"], m["lines_written"]), (8, 1, 1, 2))
        self.assertEqual(self.summary["tokens"]["total"], 5152)
        self.assertEqual(self.summary["coverage"], {"sessions": 2, "sessions_with_transcript": 1,
                                                    "prompts_share_percent": 50, "sessions_left_out": 0})
        self.assertTrue(any("1 of your 2 sessions" in note and "minimum" in note for note in self.summary["method_notes"]))

    def test_the_day_that_stood_out_is_the_day_of_most_tool_calls(self):
        self.assertEqual(self.summary["standout_day"]["date"], "2026-07-15")
        self.assertEqual(self.summary["standout_day"]["tool_calls"], 5)
        self.assertEqual(self.summary["standout_day"]["prompts"], 8)

    def test_names_and_words_are_on_the_slides_by_default_and_gone_with_counts_only(self):
        self.assertEqual(self.summary["skills"], [["changelog", 1]])
        self.assertEqual(self.summary["folders"][0], ["field-notes", 1, 24])
        self.assertEqual(self.summary["agent_kinds"], [["general-purpose", 1]])
        self.assertIn("tide", dict(self.summary["words"]["cloud"]))
        bare = summary_of(self.tmp.name, counts_only=True)
        for key in ("skills", "tools", "folders", "agent_kinds", "words"):
            self.assertNotIn(key, bare)
        text = json.dumps(bare)
        for leaked in ("tide", "ledger", "changelog", "orbit-planner", "field-notes"):
            self.assertNotIn(leaked, text)

    def test_only_short_gaps_between_prompts_count_as_conversation(self):
        hours, longest = talk_hours([0, 300, 600, 5000, 5300])
        self.assertEqual((round(hours * 3600), round(longest * 3600)), (900, 600))
        self.assertEqual(talk_hours([]), (0.0, 0.0))

    def test_days_in_a_row_cross_the_end_of_a_month(self):
        self.assertEqual(days_in_a_row([20260304, 20260228, 20260301, 20260302, 20260306, 20260307]), 3)
        self.assertEqual(days_in_a_row([]), 0)

    def test_no_path_command_argument_or_agent_name_ever_reaches_the_summary(self):
        text = json.dumps(self.summary)
        for leaked in ("/work", "private_name", "--secret-flag", "ship it", "release-train"):
            self.assertNotIn(leaked, text)


if __name__ == "__main__":
    unittest.main()
