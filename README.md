# serp-content-brief

[🇮🇷 توضیحات فارسی](README-fa.md)

**A content brief from the pages already ranking — competitor headings,
People-Also-Ask questions and word counts, with no paid API and no
scraping.**

```bash
python3 serp_brief.py --query "how to choose running shoes" \
    --html-dir examples/pages --paa examples/paa.txt
```

No `pip install`, no API key, no SERP subscription. Python 3.10+
standard library only. You save the ranking pages yourself (browser
"Save page", a crawler export, a CSV from your SEO tool); the brief is
built locally and nothing leaves your machine.

## What it does

A good brief is mostly reverse-engineering: what structure do the
ranking pages agree on, how long are they, and which questions does the
SERP keep asking? This tool answers from your saved inputs:

1. **Intent** — rule-based classification of the query
   (transactional / commercial / navigational / informational), in
   English and Persian.
2. **Word-count target** — median competitor length, rounded to the
   nearest 50, with the min–max range. Median, not max: matching the
   longest page is how briefs balloon.
3. **Must-have sections** — headings grouped across competitors by
   content tokens (stopwords removed), so "Choose the right size" and
   "How to choose the right size" count as the same section. Sections
   on at least half the pages become the recommended outline, in the
   order competitors use them.
4. **Questions to answer** — your PAA list merged with question
   headings from the competitor pages, deduplicated.
5. **Differentiation ideas** — sections only one competitor has. Not
   requirements; angles.
6. **Title patterns** — how many competitor titles contain all query
   terms, and their median length.

Persian is a first-class input, not an afterthought: Arabic Yeh/Kaf
fold to Persian forms, Persian digits fold to ASCII, and half-spaces
are handled, so the same heading written two ways still groups
together.

## Inputs

**Saved HTML pages** — a directory of `.html` files. Title, meta
description, H1–H3 headings and visible word count are extracted;
nav, footer, script and style text is excluded from the count.

**CSV export** — for when your crawler or SEO tool already has the
data:

```csv
url,title,headings,word_count
https://example.com/a,Guide A,h2:Intro|h2:Pricing|h3:Refunds,1240
```

Headings are pipe-separated; `h2:`/`h3:` prefixes are optional
(default H2). A `meta_description` column is read if present.

**PAA questions** — a text file, one question per line, copied from
the SERP by hand. `#` lines are comments.

Output is a Markdown brief (stdout or `--out`), plus `--json` for
spreadsheets and scripts.

## Example — real run on the bundled demo

`examples/pages/` holds three competitor pages I wrote for this demo
(query: *how to choose running shoes*), and `examples/paa.txt` five
PAA-style questions. Real output, abridged (full version in
[`examples/demo-brief.md`](examples/demo-brief.md)):

```text
$ python3 serp_brief.py --query "how to choose running shoes" \
      --html-dir examples/pages --paa examples/paa.txt \
      --out examples/demo-brief.md
brief written to examples/demo-brief.md (3 competitors, target ≈ 400 words, 5 must-have sections, 6 questions)
```

The brief it produces: intent *informational*, median 391 words
(min 382, max 425) → target ≈ 400; five must-have sections led by
"Know your foot type" and "Choose the right size" (both on 3/3
pages); six questions to answer; one differentiation idea
("Road or trail shoes?", one competitor only); only 1/3 titles
contain all query terms.

## How to use the brief

- **Must-have ≠ copy.** The outline is the SERP's consensus structure;
  your headings should cover the same ground in your own words, and
  the differentiation list is where you earn the click.
- **Target is a floor for depth, not a quota.** If your page answers
  every question in fewer words, ship it shorter.
- **Three competitors is a demo, not a method.** Use the top 5–10
  ranking pages for a brief you will actually write from; the
  half-the-pages threshold gets meaningful there.

## Limitations

- **No fetching.** Deliberately: scraping Google violates its terms
  and breaks constantly. Saving pages by hand or exporting from a
  crawler you already run is the supported path.
- Heading grouping is token-based, not semantic. "Sizing" and "Choose
  the right size" will not group; check the common/unique lists before
  finalizing an outline.
- Intent rules are keyword heuristics — a starting label to sanity
  check, not ground truth.
- Word count is visible text minus page chrome; it will differ a few
  percent from your crawler's number. The median across pages is what
  matters, and that is stable.

## Tests

```bash
python3 -m unittest discover -s tests
# 21 tests — normalization, intent, HTML/CSV parsing, grouping, CLI
```

The demo's headline numbers (median 391 words, target 400, five
must-have sections) are asserted by the test suite, so this README
cannot drift from the code.

## How it fits the 12-week series

Week 9 of 12 — *serp-content-brief*. The content-engine side of the
same work as week 2's striking-distance skill (which queries to
target) and week 5's
[internal-link-suggester](https://github.com/mohammad-abbasi-sh/internal-link-suggester)
(how pages connect): this one decides what a page should contain
before anyone writes it.

## License

MIT — see [LICENSE](LICENSE).

---

*Week 9 of 12 — one real SEO × AI project every Saturday.*
*Part of [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh)'s
12-week build-in-public series. Built alongside
[Almanibama](https://almanibama.ir) — German learning for Persian
speakers — and [mabbasi.ir](https://mabbasi.ir).*
