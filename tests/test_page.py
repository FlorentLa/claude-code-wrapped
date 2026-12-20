import copy
import json
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugin/skills/recap/scripts"))
from wrapped.page import render


class Sections(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.slides = {}
        self.current = None
        self.tags = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == "section":
            self.current = []
            self.slides[attrs["id"]] = self.current

    def handle_endtag(self, tag):
        if tag == "section":
            self.current = None

    def handle_data(self, data):
        if self.current is not None and data.strip():
            self.current.append(data.strip())

    def text(self, key):
        return " ".join(self.slides[key])


def sample():
    return json.loads((ROOT / "tests/fixtures/summary-sample.json").read_text(encoding="utf-8"))


ORDER = ("cover guess numbers start rhythm week clock words sayings folders actions commands tools "
         "skills models tokens shipped agents learned standout records growth months title line "
         "note card method closing").split()
VIDEO = "cover numbers rhythm clock actions tokens shipped title line closing".split()
OPTIONAL = {"skills": ["skills"], "agent_kinds": ["agents"], "folders": ["folders"],
            "words": ["words", "sayings"], "learned": ["learned"], "first_and_latest": ["growth"],
            "quarters": ["clock"], "tools": ["tools"], "titles_by_month": ["months"]}


class TestPage(unittest.TestCase):
    def test_complete_order_with_and_without_a_name(self):
        for name, lead in (("Alex", "Alex, your"), (None, "Your")):
            with self.subTest(name=name):
                html, card = render(sample(), name)
                sections = Sections(html)
                self.assertEqual(list(sections.slides), ORDER)
                self.assertIn(lead + " 2026 with Claude Code", sections.text("cover"))
                self.assertIn("left your machine", sections.text("cover"))
                self.assertIn("Your title for 2026" if name is None else "Alex, your title for 2026", card)
                self.assertEqual(sections.slides["method"][1:], sample()["method_notes"])
                self.assertIn(card, html)

    def test_only_the_cover_is_visible_before_the_player_starts(self):
        sections = Sections(render(sample())[0])
        visible = [attrs["id"] for tag, attrs in sections.tags if tag == "section" and "hidden" not in attrs]
        self.assertEqual(visible, ["cover"])

    def test_values_follow_the_summary(self):
        s = sample()
        m = s["counts"]
        m.update(prompts=45017, talk_hours=345.75, agent_hours=20, active_days=18)
        s["tokens"]["output"] = 390000
        s["models"] = [["example", 45]]
        s["replies"] = 200
        html, card = render(s)
        sections = Sections(html)
        shown = dict(m, talk_hours=346)  # hours are shown whole
        for field in ("sessions", "prompts", "talk_hours", "agent_hours", "active_days", "tool_calls"):
            self.assertIn(format(shown[field], ","), sections.slides["numbers"])
        for field in ("prompts", "talk_hours", "agent_hours", "active_days"):
            self.assertIn(format(shown[field], ","), list(ET.fromstring(card).itertext()))
        self.assertNotIn("345.75", html)
        self.assertIn(s["opening_line"], sections.slides["start"])
        self.assertIn(format(m["longest_stretch_hours"], ","), sections.slides["records"])
        self.assertNotIn("45,017", sections.text("guess"))
        self.assertIn("I worked 20 hours for you this year, at times as 17 agents at once.", sections.text("note"))
        for expected, key in (("3 novels", "tokens"), ("22.5%", "models"), ("1,385", "start"),
                              ("Wednesday at 11:00", "week"), ("180 prompts", "week"),
                              ("104.2", "growth"), ("14,620", "standout"),
                              ("The Orchestrator", "title"), ("Until 2027.", "note")):
            self.assertIn(expected, sections.text(key))
        for row in s["titles_by_month"]:
            self.assertIn(row[-1], sections.text("months"))

    def test_optional_slides_are_independent(self):
        for empty in (False, True):
            s = sample()
            for key in OPTIONAL:
                if empty:
                    s[key] = type(s[key])()
                else:
                    del s[key]
            html, card = render(s)
            sections = Sections(html)
            omitted = {slide for slides in OPTIONAL.values() for slide in slides}
            self.assertEqual(list(sections.slides), [key for key in ORDER if key not in omitted])
            self.assertIn("Together we made 5,210 commits.", sections.text("note"))
            self.assertIn(card, html)
        for key, missing in OPTIONAL.items():
            with self.subTest(key=key):
                s = sample()
                del s[key]
                self.assertEqual(list(Sections(render(s)[0]).slides), [k for k in ORDER if k not in missing])

    def test_sparse_words_and_null_month_word(self):
        s = sample()
        s["titles_by_month"][0][-1] = None
        for present, absent in (("cloud", "phrases"), ("phrases", "cloud")):
            variant = copy.deepcopy(s)
            del variant["words"][absent]
            sections = Sections(render(variant)[0])
            self.assertIn("words" if present == "cloud" else "sayings", sections.slides)
            self.assertNotIn("words" if absent == "cloud" else "sayings", sections.slides)
            self.assertIn("The Investigator", sections.text("months"))
            self.assertNotIn("None", sections.text("months"))

    def test_plain_text_is_inert_even_in_a_name_or_label(self):
        s = sample()
        marker = '<script data-probe="quoted">&</script>'
        s["top_actions"][0][0] = marker
        s["titles_by_month"][0][3] = marker
        html, card = render(s, marker)
        sections = Sections(html)
        for key in ("cover", "actions", "months", "note", "card"):
            self.assertIn(marker, sections.text(key))
        self.assertEqual(sum(tag == "script" for tag, _ in sections.tags), 1)
        self.assertNotIn(marker, html)
        self.assertNotIn(marker, card)
        self.assertIn(marker, "".join(ET.fromstring(card).itertext()))

    def test_every_free_text_field_is_encoded_where_it_is_drawn(self):
        # Words, names and labels come from a person's prompts and folders: none may become markup.
        marker = '"><img src=x onerror=alert(1)><script>x</script>&'
        s = sample()
        for rows in (s["top_actions"], s["commands"], s["tools"], s["skills"], s["models"], s["agent_kinds"],
                     s["folders"], s["quarters"], s["words"]["cloud"], s["words"]["phrases"]):
            for row in rows:
                row[:] = [marker if isinstance(cell, str) else cell for cell in row]
        for row in s["title_mix"]:
            row[1] = marker
        for row in s["titles_by_month"]:
            row[2] = row[3] = marker
        s["habits"] = [marker] * 3
        s["method_notes"] = [marker]
        s["learned"] = {marker: 3}
        s["standout_day"]["action"] = s["one_line"] = s["opening_line"] = marker
        s["title"].update(name=marker, line=marker)
        art = {"logo": 'data:image/png;base64,AA"><script>y</script>', "mascot": 'data:x" onload="z'}
        html, card = render(s, marker, art)
        sections = Sections(html)
        self.assertEqual(sum(tag == "script" for tag, _ in sections.tags), 1)
        self.assertFalse(any(attr.startswith("on") for _tag, attrs in sections.tags for attr in attrs))
        # Only the header logo and the two pictures of the card may load anything, and only from the data given.
        loaded = [attrs.get("src") or attrs.get("href") for tag, attrs in sections.tags if tag in ("img", "image")]
        self.assertEqual(sorted(set(loaded)), sorted(art.values()))
        self.assertNotIn("<script>x", html)
        self.assertNotIn("<script>y", html)
        root = ET.fromstring(card)
        self.assertNotIn("script", {node.tag.rsplit("}", 1)[-1] for node in root.iter()})
        self.assertFalse(any(attr.startswith("on") for node in root.iter() for attr in node.attrib))
        self.assertIn(marker, list(root.itertext()))

    def test_card_contains_only_its_public_fields(self):
        s = sample()
        _, original = render(s, "Alex")
        for key in ("words", "skills", "agent_kinds", "folders", "tools", "titles_by_month", "commands"):
            s[key] = type(s[key])()
        html, card = render(s, "Alex")
        self.assertEqual(card, original)
        self.assertEqual(html.count(card), 1)
        root = ET.fromstring(card)
        self.assertEqual((root.get("width"), root.get("height")), ("1200", "630"))
        allowed = {"svg", "rect", "text", "g", "circle", "path"}
        for node in root.iter():
            self.assertIn(node.tag.rsplit("}", 1)[-1], allowed)
            self.assertFalse(any("href" in attr for attr in node.attrib))

    def test_the_video_is_cut_from_slides_that_hold_no_name_and_no_word(self):
        probe = "NAME-PROBE"
        s = sample()
        for rows in (s["tools"], s["skills"], s["agent_kinds"], s["folders"], s["words"]["cloud"],
                     s["words"]["phrases"]):
            for row in rows:
                row[:] = [probe if isinstance(cell, str) else cell for cell in row]
        for row in s["titles_by_month"]:
            row[3] = probe
        sections = Sections(render(s, "Alex")[0])
        seconds = {attrs["id"]: float(attrs["data-seconds"]) for tag, attrs in sections.tags
                   if tag == "section" and "data-seconds" in attrs}
        self.assertEqual(list(seconds), VIDEO)
        self.assertEqual(sum(seconds.values()), 39.5)
        for key in ("tools", "skills", "agents", "folders", "words", "sayings", "months"):
            self.assertIn(probe, sections.text(key))  # the probe is drawn wherever a name or a word goes
        for key in VIDEO:
            self.assertNotIn(probe, sections.text(key))

    def test_what_gets_posted_says_it_is_unofficial(self):
        html, card = render(sample(), "Alex")
        self.assertIn("closing", VIDEO)  # the last slide of the video carries the sentence
        self.assertIn("Not affiliated with Anthropic", Sections(html).text("closing"))
        self.assertIn("not affiliated with Anthropic", "".join(ET.fromstring(card).itertext()))

    def test_the_card_slide_offers_the_card_and_the_video(self):
        def offered(summary):
            tags = Sections(render(summary)[0]).tags
            return [attrs.get("id") for tag, attrs in tags if tag == "button" and attrs.get("class") == "download"]
        self.assertEqual(offered(sample()), ["download", "video"])
        untitled = sample()
        del untitled["title"]
        self.assertEqual(offered(untitled), [])

    def test_without_claude_codes_pictures_each_title_has_its_own_mark_on_the_record(self):
        s = sample()
        shapes = set()
        for key, name, _ in s["title_mix"]:
            s["title"].update(key=key, name=name)
            html, card = render(s)
            record = re.search(r'<svg class="pressing".*?</svg>', html, re.S).group(0)
            paths = re.findall(r'<path d="[^"]+"', record)
            self.assertTrue(paths, key)
            shapes.add(str(paths))
            self.assertNotIn("<image", card)
            self.assertNotIn("<img", html)
        self.assertEqual(len(shapes), len(s["title_mix"]))

    def test_claude_codes_own_logo_and_mascot_replace_every_invented_emblem(self):
        art = {"logo": "data:image/png;base64,TE9HTw==", "mascot": "data:image/svg+xml;base64,TUFTQ09U"}
        html, card = render(sample(), "Alex", art)
        root = ET.fromstring(card)
        pictures = [node.get("href") for node in root.iter() if node.tag.endswith("image")]
        self.assertEqual(pictures, [art["logo"], art["mascot"]])
        self.assertEqual(root.findall(".//{*}g[@transform]/{*}g/{*}path"), [])  # no title mark on the card
        sections = Sections(html)
        header = [attrs for tag, attrs in sections.tags if tag == "img"]
        self.assertEqual([attrs["src"] for attrs in header], [art["logo"]])
        record = re.search(r'<svg class="pressing".*?</svg>', html, re.S).group(0)
        self.assertIn(art["mascot"], record)
        self.assertNotIn("<path", record)
        for tag, attrs in sections.tags:
            for attr in ("src", "href"):
                self.assertTrue(attrs.get(attr, "data:").startswith("data:"), (tag, attr))

    def test_page_has_no_external_resources_or_network_calls(self):
        html, _ = render(sample())
        self.assertNotRegex(html.replace("http://www.w3.org/2000/svg", ""), r"(?i)https?:|@import\b")
        self.assertNotRegex(html, r"\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts)\s*\(")
        for tag, attrs in Sections(html).tags:
            self.assertNotIn(tag, ("link", "iframe", "object", "embed", "source"))
            self.assertFalse(any(attr in attrs for attr in ("src", "srcset", "href")), tag)
        urls = re.findall(r"url\((.*?)\)", html)
        self.assertTrue(all(url.startswith("#") for url in urls), urls)
        self.assertIn("connect-src 'none'", html)


if __name__ == "__main__":
    unittest.main()

