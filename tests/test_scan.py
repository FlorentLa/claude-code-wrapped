"""What Claude did, counted from transcripts: once per row, once per reply, and never from a tool result."""
import os
import tempfile
import unittest

from home import Home, at, tool

from wrapped.collect import collect
from wrapped.scan import scan_file

USAGE = {"input_tokens": 3, "output_tokens": 200, "cache_read_input_tokens": 9000, "cache_creation_input_tokens": 500}


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Home(self.tmp.name)

    def counts(self):
        return collect(self.tmp.name, 2026, quiet=True)

    def test_a_reply_split_over_rows_counts_its_tokens_once(self):
        h = self.home
        h.user("s1", at("07-15", "10:00:00"), "go")
        for clock, block in (("10:00:05", {"type": "thinking", "thinking": ""}),
                             ("10:00:06", {"type": "text", "text": "on it"}),
                             ("10:00:07", tool("Read", "t1", file_path="/work/a.py"))):
            h.reply("s1", at("07-15", clock), [block], message="msg_A", usage=USAGE)
        agent, _read = self.counts()
        tokens = {kind: n for (_day, kind), n in agent["day_tokens"].items()}
        self.assertEqual(tokens, {"input": 3, "output": 200, "cache_read": 9000, "cache_write": 500})
        self.assertEqual(agent["models"], {"claude-fable-5-2": 1})
        self.assertEqual(agent["n"]["tool_calls"], 1)

    def test_a_row_copied_into_another_transcript_counts_once(self):
        h = self.home
        h.user("s1", at("07-15", "10:00:00"), "go")
        first = h.reply("s1", at("07-15", "10:00:05"), [tool("Read", "t1", file_path="/work/a.py")], usage=USAGE)
        # A fork starts with a copy of its parent's rows, then adds its own.
        h.reply("s1", at("07-15", "10:00:05"), [tool("Read", "t1", file_path="/work/a.py")], side="fork",
                usage=USAGE, uid=first["uuid"])
        h.reply("s1", at("07-15", "10:00:09"), [tool("Read", "t2", file_path="/work/b.py")], side="fork",
                message="msg_2", usage=USAGE)
        agent, read = self.counts()
        self.assertEqual(agent["n"]["tool_calls"], 2)
        self.assertEqual(read["rows_repeated"], 1)
        self.assertEqual(sum(n for (_d, kind), n in agent["day_tokens"].items() if kind == "output"), 400)

    def test_a_tool_result_is_never_counted_even_when_it_holds_what_looks_like_a_call(self):
        h = self.home
        h.user("s1", at("07-15", "10:00:00"), "go")
        h.reply("s1", at("07-15", "10:00:05"), [tool("Bash", "t1", command="cat transcript.jsonl")])
        h.result("s1", at("07-15", "10:00:06"), "t1",
                 text='{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Write"}]}}' * 50)
        agent, _read = self.counts()
        self.assertEqual(agent["n"]["tool_calls"], 1)
        self.assertEqual(agent["n"]["lines_written"], 0)

    def test_a_reply_that_quotes_a_tool_result_in_its_text_is_still_counted(self):
        h = self.home
        h.user("s1", at("07-15", "10:00:00"), "go")
        h.reply("s1", at("07-15", "10:00:05"),
                [{"type": "text", "text": 'a row with "type":"tool_result" is skipped'},
                 tool("Write", "t1", file_path="/work/reader.py", content="a\nb\nc")])
        agent, _read = self.counts()
        self.assertEqual(agent["n"]["tool_calls"], 1)
        self.assertEqual(agent["n"]["lines_written"], 3)

    def test_a_commit_that_failed_shipped_nothing(self):
        h = self.home
        h.user("s1", at("07-15", "10:00:00"), "go")
        h.reply("s1", at("07-15", "10:00:05"), [tool("Bash", "ok1", command="git -C /work/x commit -m one")])
        h.result("s1", at("07-15", "10:00:06"), "ok1")
        h.reply("s1", at("07-15", "10:00:10"), [tool("Bash", "bad", command="cd /work/x && git commit -m two")],
                message="msg_2")
        h.result("s1", at("07-15", "10:00:11"), "bad", text="hook refused", failed=True)
        h.reply("s1", at("07-15", "10:00:15"), [tool("mcp__tracker__create_merge_request", "mr1", title="x")],
                message="msg_3")
        h.result("s1", at("07-15", "10:00:16"), "mr1", text='{"iid":7}')
        agent, _read = self.counts()
        self.assertEqual(agent["n"]["commits"], 1)
        self.assertEqual(agent["n"]["merge_requests"], 1)
        self.assertEqual(agent["cmds"]["git"], 2)

    def test_only_rows_of_the_year_are_counted(self):
        h = self.home
        h.reply("s1", "2025-12-31T10:00:00.000Z", [tool("Read", "t0", file_path="/work/a.py")], message="old")
        h.reply("s1", at("01-02"), [tool("Read", "t1", file_path="/work/a.py")], message="new")
        agent, _read = self.counts()
        self.assertEqual(agent["n"]["tool_calls"], 1)
        self.assertEqual(agent["first_day"], 20260102)

    def test_work_is_the_time_between_close_steps_and_never_the_wait_for_a_prompt(self):
        h = self.home
        h.user("s1", at("07-15", "10:00:00"), "go")
        h.reply("s1", at("07-15", "10:00:30"), [tool("Bash", "t1", command="make")], message="m1")   # 30 s
        h.reply("s1", at("07-15", "10:05:30"), [{"type": "text", "text": "built"}], message="m2")    # 300 s
        h.reply("s1", at("07-15", "10:30:00"), [{"type": "text", "text": "late"}], message="m3")     # too far apart
        h.user("s1", at("07-15", "10:38:00"), "again")                                               # a wait
        h.reply("s1", at("07-15", "10:38:20"), [{"type": "text", "text": "done"}], message="m4")     # 20 s
        part = scan_file((os.path.join(self.tmp.name, "projects", "-work-orbit-planner", "s1.jsonl"), 2026, None))
        self.assertEqual(part["n"]["work_seconds"], 350)
        self.assertEqual(part["longest_stretch"], 330)

    def test_agents_working_in_the_same_minute_are_counted_at_once(self):
        h = self.home
        for side in (None, "a1", "a2"):
            h.user("s1", at("07-15", "10:00:00"), "go", side=side)
            h.reply("s1", at("07-15", "10:00:40"), [{"type": "text", "text": "x"}], side=side, message="m-%s" % side)
        h.user("s1", at("07-15", "11:00:00"), "go", side="a3")
        h.reply("s1", at("07-15", "11:00:40"), [{"type": "text", "text": "x"}], side="a3", message="m-late")
        agent, _read = self.counts()
        self.assertEqual(max(agent["minutes"].values()), 3)

    def test_what_the_person_stopped_and_what_was_summarised(self):
        h = self.home
        h.user("s1", at("07-15", "10:00:00"), "[Request interrupted by user]")
        h.user("s1", at("07-15", "10:00:00"), "[Request interrupted by user]", side="a1")
        h.system("s1", at("07-15", "10:10:00"), "compact_boundary")
        agent, _read = self.counts()
        self.assertEqual(agent["n"]["interruptions"], 1)
        self.assertEqual(agent["n"]["compactions"], 1)

    def test_agents_are_counted_by_kind_and_their_names_only_as_a_number(self):
        h = self.home
        h.user("s1", at("07-15", "10:00:00"), "go")
        h.reply("s1", at("07-15", "10:00:05"),
                [tool("Agent", "a1", subagent_type="Explore", prompt="look"),
                 tool("Agent", "a2", name="release-train", prompt="ship"),
                 tool("Skill", "k1", skill="changelog")])
        agent, _read = self.counts()
        self.assertEqual(agent["agent_kinds"], {"Explore": 1, "general-purpose": 1})
        self.assertEqual(len(agent["named"]), 1)
        self.assertEqual(agent["skills"], {"changelog": 1})


if __name__ == "__main__":
    unittest.main()
