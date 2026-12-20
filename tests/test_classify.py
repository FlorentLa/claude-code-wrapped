"""Which program a command runs, which action a tool call is, and which title the actions earn."""
import collections
import unittest

import home  # noqa: F401  (puts the scripts on the path)

from wrapped import classify, story, tables
from wrapped.summarise import _model_name, weigh


class ClassifyTest(unittest.TestCase):
    def test_the_program_is_found_behind_what_a_command_line_starts_with(self):
        cases = {
            "git status": "git",
            "cd /work/x && git commit -m one": "git",
            "FOO=1 BAR='a b' python3 run.py --fast": "python",
            "rtk git log": "git",
            "timeout 60 npm test": "npm",
            "/opt/homebrew/bin/python3.11 x.py": "python",
            "mkdir -p out": "mkdir",
            "./scripts/deploy.sh prod": "own scripts",
            "secret-company-tool --token abc": "other",
            "": "other",
        }
        for command, expected in cases.items():
            self.assertEqual(classify.program(command), expected, command)

    def test_a_name_that_is_not_on_the_list_never_reaches_a_slide(self):
        self.assertEqual(classify.program("secret-company-tool x"), "other")
        self.assertNotIn("other", tables.COMMAND_ACTION)

    def test_commands_count_as_the_action_of_their_list(self):
        for name, action in (("git", "build"), ("ssh", "remote"), ("python", "script"), ("own scripts", "script"),
                             ("ffmpeg", "render"), ("grep", "peek")):
            self.assertEqual(tables.COMMAND_ACTION[name], action)
        self.assertNotIn("mkdir", tables.COMMAND_ACTION)

    def test_file_writes_are_notes_memory_new_files_or_edits(self):
        self.assertEqual(classify.write_action("write", "/work/src/a.py"), "create")
        self.assertEqual(classify.write_action("edit", "/work/src/a.py"), "edit")
        self.assertEqual(classify.write_action("write", "/work/docs/plan.md"), "note")
        self.assertEqual(classify.write_action("write", "/home/a/.claude/projects/-w/memory/rule.md"), "memory")
        self.assertEqual(classify.lines_written("write", {"content": "a\nb\nc"}), 3)
        self.assertEqual(classify.lines_written("edit", {"old_string": "x", "new_string": "y\nz"}), 2)

    def test_mcp_tools_are_sorted_by_what_their_names_say(self):
        cases = {("tracker", "create_merge_request"): "review", ("ci", "pipeline_status"): "pipeline",
                 ("tracker", "retry_job"): "pipeline", ("tracker", "create_issue"): "issue",
                 ("tracker", "create_branch"): None, ("reviews", "add_code_review_comment"): "review",
                 ("slack", "post_message"): "chat", ("playwright", "browser_click"): "browse",
                 ("search", "web_search"): "lookup", ("unknown", "do_thing"): None}
        for (server, name), expected in cases.items():
            self.assertEqual(classify.mcp_action(server, name), expected, (server, name))

    def test_every_action_has_a_label_and_every_weighted_action_exists(self):
        counted = set(tables.COMMAND_ACTION.values()) | set(classify.TOOL_ACTION.values()) \
            | set(classify.FILE_WRITES.values()) | {action for _rule, action in classify.MCP_RULES} | {"note", "memory"}
        self.assertEqual(counted, set(tables.ACTIONS))
        weighted = [action for _title, _line, weights in tables.TITLES.values() for action in weights]
        self.assertEqual(len(weighted), len(set(weighted)))            # an action feeds one title only
        self.assertEqual(set(weighted), set(tables.ACTIONS) - {"skill"})

    def test_what_ships(self):
        self.assertEqual(classify.shipped("Bash", {"command": "git -C /w commit -m x"}), "commits")
        self.assertEqual(classify.shipped("Bash", {"command": "git log --grep commit"}), None)
        self.assertEqual(classify.shipped("Bash", {"command": "cd /w && git -C \"/w x\" --no-pager commit -m y"}), "commits")
        self.assertEqual(classify.shipped("Bash", {"command": "gh pr create --fill"}), "merge_requests")
        self.assertEqual(classify.shipped("mcp__tracker__create_issue", {}), "issues")
        self.assertIsNone(classify.shipped("mcp__tracker__get_issue", {}))

    def test_the_title_follows_the_weighted_actions(self):
        edits = weigh(collections.Counter(edit=500, build=300, read=200))
        self.assertEqual(edits, {"orchestrator": 0, "builder": 2100, "inventor": 0, "architect": 0, "experimenter": 0,
                                 "investigator": 200, "writer": 0})
        handed = weigh(collections.Counter(edit=500, agent=200, relay=100))
        self.assertEqual(max(handed, key=handed.get), "orchestrator")
        looks = weigh(collections.Counter(read=900, peek=900, edit=500))
        self.assertEqual(max(looks, key=looks.get), "investigator")

    def test_the_day_is_cut_in_quarters_from_six(self):
        self.assertEqual([tables.quarter_of(h) for h in (6, 11, 12, 17, 18, 23, 0, 5)], [0, 0, 1, 1, 2, 2, 3, 3])

    def test_one_line_for_the_year(self):
        actions = collections.Counter(agent=40, relay=1200, edit=5000)
        self.assertEqual(story.one_line("orchestrator", actions, 1, 9),
                         "An orchestrator at heart: 1,200 messages between agents, mostly on Tuesday mornings.")
        self.assertEqual(story.one_line("builder", collections.Counter(), None, None), "A builder at heart.")

    def test_one_model_under_several_names_is_one_model(self):
        for raw in ("claude-opus-5-5", "claude-opus-5-5[1m]", "global.anthropic.claude-opus-5-5[1m]",
                    "us.anthropic.claude-opus-5-5-v1:0"):
            self.assertEqual(_model_name(raw), "opus-5-5", raw)
        self.assertEqual(_model_name("claude-haiku-4-5-20251001"), "haiku-4-5")


if __name__ == "__main__":
    unittest.main()
