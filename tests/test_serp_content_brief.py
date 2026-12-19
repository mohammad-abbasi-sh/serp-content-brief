import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from serp_content_brief import (build_brief, classify_intent, is_question,
                                load_html_dir, load_paa, normalize,
                                parse_csv, parse_html, render_markdown)
from serp_content_brief.text import content_tokens, word_count

ROOT = Path(__file__).resolve().parent.parent


class TestText(unittest.TestCase):
    def test_persian_arabic_letters_fold(self):
        self.assertEqual(normalize("كفش رانينگ"), normalize("کفش رانینگ"))

    def test_persian_digits_fold(self):
        self.assertEqual(normalize("۵۰۰ کیلومتر"), "500 کیلومتر")

    def test_content_tokens_drop_stopwords(self):
        self.assertEqual(content_tokens("How to choose the right size"),
                         ["choose", "right", "size"])

    def test_word_count_persian(self):
        self.assertEqual(word_count("کفش رانینگ خوب است"), 4)

    def test_question_detection(self):
        self.assertTrue(is_question("When should you replace your shoes?"))
        self.assertTrue(is_question("چگونه کفش رانینگ انتخاب کنیم؟"))
        self.assertFalse(is_question("How to choose the right size"))
        self.assertFalse(is_question("Choose the right size"))

    def test_intent_rules(self):
        self.assertEqual(classify_intent("buy running shoes"),
                         "transactional")
        self.assertEqual(classify_intent("خرید کفش رانینگ"),
                         "transactional")
        self.assertEqual(classify_intent("best running shoes"),
                         "commercial")
        self.assertEqual(classify_intent("how to choose running shoes"),
                         "informational")
        self.assertEqual(classify_intent("running shoes"), "informational")


class TestParse(unittest.TestCase):
    HTML = """<html><head><title>T</title>
    <meta name="description" content="D"></head><body>
    <nav>menu words here</nav><h1>Main</h1><p>one two three</p>
    <h2>Section</h2><script>var x = "ignored words";</script>
    <footer>footer words</footer></body></html>"""

    def test_parse_html_fields(self):
        page = parse_html(self.HTML, url="a.html")
        self.assertEqual(page.title, "T")
        self.assertEqual(page.meta_description, "D")
        self.assertEqual(page.headings, [(1, "Main"), (2, "Section")])

    def test_parse_html_skips_nav_script_footer(self):
        page = parse_html(self.HTML)
        # title + h1 + paragraph + h2 = 1+1+3+1 words, chrome excluded
        self.assertEqual(page.words, 6)

    def test_parse_csv(self):
        pages = parse_csv(
            "url,title,headings,word_count\n"
            "https://x.example/a,Title A,h2:Intro|h3:Detail|Plain,\"1,200\"\n")
        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0].headings,
                         [(2, "Intro"), (3, "Detail"), (2, "Plain")])
        self.assertEqual(pages[0].words, 1200)

    def test_parse_csv_bom_and_empty_rows(self):
        pages = parse_csv("\ufeffurl,title,headings,word_count\n, , ,\n")
        self.assertEqual(pages, [])

    def test_load_paa(self):
        self.assertEqual(load_paa("# comment\n- First?\n\nSecond?\n"),
                         ["First?", "Second?"])


class TestBrief(unittest.TestCase):
    def demo_brief(self):
        pages = load_html_dir(ROOT / "examples" / "pages")
        paa = load_paa((ROOT / "examples" / "paa.txt")
                       .read_text(encoding="utf-8"))
        return build_brief("how to choose running shoes", pages, paa)

    def test_demo_numbers(self):
        brief = self.demo_brief()
        self.assertEqual(brief["competitors"], 3)
        self.assertEqual(brief["intent"], "informational")
        self.assertEqual(brief["word_count"]["median"], 391)
        self.assertEqual(brief["word_count"]["target"], 400)
        self.assertEqual(len(brief["must_have_sections"]), 5)
        self.assertEqual(brief["titles"]["with_query_terms"], 1)

    def test_heading_variants_group_together(self):
        brief = self.demo_brief()
        labels = {g["label"]: g["page_count"]
                  for g in brief["must_have_sections"]}
        self.assertEqual(labels["Know your foot type"], 3)
        self.assertEqual(labels["Choose the right size"], 3)
        self.assertEqual(labels["Cushioning and heel drop"], 2)

    def test_questions_deduped_paa_first(self):
        brief = self.demo_brief()
        self.assertEqual(brief["questions"][0],
                         "How often should you buy new running shoes?")
        self.assertEqual(
            brief["questions"].count("When should you replace your shoes?"),
            1)
        self.assertIn("Road or trail shoes?", brief["questions"])
        self.assertNotIn("How to choose the right size",
                         brief["questions"])

    def test_unique_section_is_differentiation(self):
        brief = self.demo_brief()
        self.assertEqual([g["label"] for g in brief["unique_sections"]],
                         ["Road or trail shoes?"])

    def test_persian_heading_grouping(self):
        pages = parse_csv(
            "url,title,headings,word_count\n"
            "a,خرید کفش,انتخاب سايز مناسب|بودجه,800\n"
            "b,کفش رانینگ,انتخاب سایز مناسب|جنس رویه,900\n")
        brief = build_brief("خرید کفش رانینگ", pages)
        self.assertEqual(brief["intent"], "transactional")
        must = {g["page_count"] for g in brief["must_have_sections"]}
        self.assertIn(2, must)

    def test_empty_pages_rejected(self):
        with self.assertRaises(ValueError):
            build_brief("query", [])

    def test_markdown_render(self):
        md = render_markdown(self.demo_brief())
        self.assertIn("# Content brief — how to choose running shoes", md)
        self.assertIn("target ≈ 400 words", md)
        self.assertIn("| competitor-a.html | 391 | 5 |", md)


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "serp_brief.py"), *args],
            capture_output=True, text=True, cwd=ROOT)

    def test_cli_demo(self):
        r = self.run_cli("--query", "how to choose running shoes",
                         "--html-dir", "examples/pages",
                         "--paa", "examples/paa.txt")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Recommended outline", r.stdout)

    def test_cli_json_and_out(self):
        with tempfile.TemporaryDirectory() as td:
            out, js = Path(td) / "b.md", Path(td) / "b.json"
            r = self.run_cli("--query", "how to choose running shoes",
                             "--html-dir", "examples/pages",
                             "--out", str(out), "--json", str(js))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("brief written", r.stdout)
            data = json.loads(js.read_text(encoding="utf-8"))
            self.assertEqual(data["word_count"]["target"], 400)

    def test_cli_requires_input(self):
        r = self.run_cli("--query", "anything")
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
