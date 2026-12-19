"""serp-content-brief: content briefs from competitor headings + PAA.

Zero dependencies, no paid APIs, no scraping — you bring saved HTML
pages or a CSV export, it brings the structure.
"""
from .analyze import build_brief, render_markdown
from .parse import Page, load_html_dir, load_paa, parse_csv, parse_html
from .text import classify_intent, is_question, normalize

__version__ = "1.0.0"
__all__ = ["build_brief", "render_markdown", "Page", "load_html_dir",
           "load_paa", "parse_csv", "parse_html", "classify_intent",
           "is_question", "normalize", "__version__"]
