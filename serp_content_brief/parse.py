"""Read competitor pages from saved HTML files or a CSV export.

No scraping and no paid API: you save the ranking pages yourself
(browser "Save page", a crawler export, ...) or hand over a CSV with
url,title,headings,word_count columns. Everything stays local.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

from .text import word_count

_SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer",
              "header", "aside", "form"}


@dataclass
class Page:
    url: str
    title: str = ""
    meta_description: str = ""
    headings: list[tuple[int, str]] = field(default_factory=list)  # (level, text)
    words: int = 0

    @property
    def h2s(self) -> list[str]:
        return [t for lvl, t in self.headings if lvl == 2]


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.meta_description = ""
        self.headings: list[tuple[int, str]] = []
        self.text_parts: list[str] = []
        self._skip_depth = 0
        self._capture: str | None = None   # "title" or "h1".."h6"
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
        if tag == "meta" and (attrs.get("name") or "").lower() == "description":
            self.meta_description = (attrs.get("content") or "").strip()
        if tag == "title" or re.fullmatch(r"h[1-6]", tag):
            self._capture, self._buf = tag, []

    def handle_endtag(self, tag):
        if tag in _SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
        if self._capture == tag:
            text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
            if tag == "title":
                self.title = text
            elif text:
                self.headings.append((int(tag[1]), text))
            self._capture, self._buf = None, []

    def handle_data(self, data):
        if self._capture:
            self._buf.append(data)
        if not self._skip_depth:
            self.text_parts.append(data)


def parse_html(html: str, url: str = "") -> Page:
    p = _PageParser()
    p.feed(html)
    body = " ".join(p.text_parts)
    return Page(url=url, title=p.title,
                meta_description=p.meta_description,
                headings=p.headings, words=word_count(body))


def load_html_dir(directory: str | Path) -> list[Page]:
    """Every .html/.htm file in the directory, sorted by filename."""
    pages = []
    for path in sorted(Path(directory).glob("*")):
        if path.suffix.lower() in {".html", ".htm"} and path.is_file():
            pages.append(parse_html(
                path.read_text(encoding="utf-8", errors="replace"),
                url=path.name))
    return pages


def parse_csv(text: str) -> list[Page]:
    """CSV with url,title,headings,word_count (headings pipe-separated,
    optional 'h2:'/'h3:' prefixes; meta_description optional)."""
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames:
        return []
    fields = {f.strip().lower(): f for f in reader.fieldnames if f}
    pages = []
    for row in reader:
        def get(name: str) -> str:
            return (row.get(fields[name]) or "").strip() if name in fields else ""
        headings = []
        for raw in get("headings").split("|"):
            raw = raw.strip()
            if not raw:
                continue
            m = re.match(r"h([1-6])\s*:\s*(.+)", raw, flags=re.I)
            headings.append((int(m.group(1)), m.group(2).strip())
                            if m else (2, raw))
        words_raw = re.sub(r"[^\d]", "", get("word_count"))
        pages.append(Page(url=get("url"), title=get("title"),
                          meta_description=get("meta_description"),
                          headings=headings,
                          words=int(words_raw) if words_raw else 0))
    return [p for p in pages if p.url or p.title or p.headings]


def load_paa(text: str) -> list[str]:
    """People-Also-Ask questions: one per line, '#' comments allowed."""
    out = []
    for line in text.splitlines():
        line = line.strip().lstrip("-*• ").strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out
