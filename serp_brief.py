#!/usr/bin/env python3
"""serp-content-brief CLI — build a content brief from the SERP you saved.

Examples:
  python3 serp_brief.py --query "how to choose running shoes" \
      --html-dir examples/pages --paa examples/paa.txt
  python3 serp_brief.py --query "خرید کفش رانینگ" \
      --csv competitors.csv --out brief.md --json brief.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from serp_content_brief import (build_brief, load_html_dir, load_paa,
                                parse_csv, render_markdown)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Content brief from competitor headings and PAA "
                    "questions — no paid APIs, standard library only.")
    ap.add_argument("--query", required=True, help="target search query")
    ap.add_argument("--html-dir",
                    help="directory of saved competitor .html pages")
    ap.add_argument("--csv",
                    help="CSV with url,title,headings,word_count columns "
                         "(headings pipe-separated)")
    ap.add_argument("--paa", help="text file of People-Also-Ask "
                                  "questions, one per line")
    ap.add_argument("--out", help="write the Markdown brief here "
                                  "(default: stdout)")
    ap.add_argument("--json", dest="json_out",
                    help="also write the brief as JSON here")
    args = ap.parse_args(argv)

    pages = []
    if args.html_dir:
        pages += load_html_dir(args.html_dir)
    if args.csv:
        pages += parse_csv(Path(args.csv).read_text(encoding="utf-8"))
    if not pages:
        ap.error("no competitor pages found — pass --html-dir and/or "
                 "--csv with at least one page")

    paa = load_paa(Path(args.paa).read_text(encoding="utf-8")) \
        if args.paa else []
    brief = build_brief(args.query, pages, paa)
    markdown = render_markdown(brief)

    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
        print(f"brief written to {args.out} "
              f"({brief['competitors']} competitors, "
              f"target ≈ {brief['word_count']['target']} words, "
              f"{len(brief['must_have_sections'])} must-have sections, "
              f"{len(brief['questions'])} questions)")
    else:
        print(markdown)
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(brief, ensure_ascii=False, indent=2),
            encoding="utf-8")
        print(f"json written to {args.json_out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
