"""The words on the slides are typed words only, and never from a single prompt."""
import unittest

import home  # noqa: F401  (puts the scripts on the path)

from wrapped.words import count_words, sentences


class WordsTest(unittest.TestCase):
    def test_pasted_text_code_links_and_paths_are_dropped(self):
        typed = sentences("please check the mooring\n"
                          "[Pasted text #1 +40 lines]\n"
                          "```\nsecretfunction(password)\n```\n"
                          "see /Users/alex/dev/hidden-project/file.py and https://internal.example/x\n"
                          "run `kubectl delete` now\n"
                          + "plain words in a long pasted line " * 20)
        words = {w for s in typed for w in s}
        self.assertIn("mooring", words)
        for leaked in ("secretfunction", "password", "hidden", "internal", "kubectl", "pasted", "plain"):
            self.assertNotIn(leaked, words)

    def test_a_word_from_fewer_than_four_prompts_is_never_shown(self):
        prompts = [("2026-07", "check the roster")] * 4 + [("2026-07", "the codename is bluebird")] * 3
        shown = dict(count_words(prompts)["cloud"])
        self.assertEqual(shown.get("roster"), 4)
        self.assertNotIn("bluebird", shown)
        self.assertNotIn("codename", shown)

    def test_a_saying_needs_four_prompts_and_does_not_end_on_a_small_word(self):
        prompts = [("2026-07", "keep it small on the dock")] * 6 + [("2026-08", "read it again")] * 3
        phrases = dict(count_words(prompts)["phrases"])
        self.assertIn("keep it small", phrases)
        self.assertNotIn("read it again", phrases)
        self.assertFalse(any(p.split()[-1] in ("the", "on", "a") for p in phrases))

    def test_the_word_of_a_month_is_the_one_said_much_more_that_month(self):
        prompts = [("2026-07", "check the ledger today")] * 9 + [("2026-08", "check the tide today")] * 9 \
            + [("2026-09", "check the dock today")] * 3
        months = count_words(prompts)["month_words"]
        self.assertEqual(months, {"2026-07": "ledger", "2026-08": "tide"})  # three prompts name no word


if __name__ == "__main__":
    unittest.main()
