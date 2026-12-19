"""What the person typed, read from the prompt box history."""
import tempfile
import unittest

from home import Home, at, seconds, tool

from wrapped.history import own, place_of, read_history


class HistoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Home(self.tmp.name)

    def test_prompts_and_slash_commands_are_told_apart_and_shell_lines_dropped(self):
        h = self.home
        h.typed(at("07-15", "09:00:00"), "s1", "make the build green")
        h.typed(at("07-15", "09:05:00"), "s1", "/changelog the cover")
        h.typed(at("07-15", "09:06:00"), "s1", "!ls -la")
        h.typed("2025-12-30T09:00:00.000Z", "s0", "last year")
        entries = read_history(self.tmp.name, 2026)
        self.assertEqual([(e.text, e.command) for e in entries],
                         [("make the build green", None), ("/changelog the cover", "changelog")])
        self.assertEqual(entries[0].local.tm_hour, 9)

    def test_a_folder_is_named_without_its_path_and_a_worktree_counts_as_its_repository(self):
        self.assertEqual(place_of("/Users/alex/dev/orbit-planner"), "orbit-planner")
        self.assertEqual(place_of("/Users/alex/dev/orbit-planner/.claude/worktrees/agent-a1"), "orbit-planner")
        self.assertIsNone(place_of(""))

    def test_a_recent_session_without_a_transcript_was_driven_by_a_script_and_is_left_out(self):
        h = self.home
        h.typed(at("03-01"), "old-and-cleaned-up", "written long ago")
        h.typed(at("12-10"), "kept", "typed by the person")
        h.typed(at("12-11"), "driven", "Use the Agent tool once")
        h.reply("kept", at("12-10", "10:00:05"), [tool("Read", "t1", file_path="/work/a.py")])
        entries = read_history(self.tmp.name, 2026)
        kept, left_out = own(entries, {"kept"}, self.tmp.name, now=seconds(at("12-18")))
        self.assertEqual([e.session for e in kept], ["old-and-cleaned-up", "kept"])
        self.assertEqual(left_out, 1)


if __name__ == "__main__":
    unittest.main()
