"""Turn competitor pages into a content brief.

Headings are grouped by their content tokens (stopwords removed), so
"Choose the right size", "How to choose the right size" and the Persian
equivalent written with Arabic Yeh/Kaf land in one group. A group that
appears on at least half the pages is a must-have section; groups on a
single page are differentiation ideas, not requirements.
"""
from __future__ import annotations

import statistics
from collections import Counter, defaultdict

from .parse import Page
from .text import classify_intent, content_tokens, is_question, normalize


def _group_headings(pages: list[Page]) -> list[dict]:
    groups: dict[frozenset, dict] = {}
    for pi, page in enumerate(pages):
        seen_on_page: set[frozenset] = set()
        for pos, (level, text) in enumerate(page.headings):
            if level not in (2, 3):
                continue
            key = frozenset(content_tokens(text))
            if not key:
                continue
            g = groups.setdefault(key, {
                "labels": Counter(), "pages": set(), "levels": Counter(),
                "positions": [], "examples": []})
            g["labels"][text] += 1
            g["levels"][level] += 1
            if key not in seen_on_page:
                g["pages"].add(pi)
                g["positions"].append(pos)
                seen_on_page.add(key)
            if text not in g["examples"]:
                g["examples"].append(text)
    out = []
    for g in groups.values():
        out.append({
            "label": g["labels"].most_common(1)[0][0],
            "level": g["levels"].most_common(1)[0][0],
            "page_count": len(g["pages"]),
            "median_position": statistics.median(g["positions"]),
            "variants": g["examples"],
        })
    out.sort(key=lambda g: (-g["page_count"], g["median_position"],
                            g["label"]))
    return out


def _round50(n: float) -> int:
    return int(round(n / 50.0) * 50)


def build_brief(query: str, pages: list[Page],
                paa: list[str] | None = None) -> dict:
    if not pages:
        raise ValueError("no competitor pages given")
    n = len(pages)
    words = sorted(p.words for p in pages if p.words > 0)
    groups = _group_headings(pages)
    must_have = [g for g in groups if g["page_count"] * 2 >= n
                 and g["page_count"] >= 2] or \
                [g for g in groups if g["page_count"] == n]
    common = [g for g in groups if g not in must_have
              and g["page_count"] >= 2]
    unique = [g for g in groups if g["page_count"] == 1]

    questions: list[str] = []
    seen_q: set[str] = set()
    for q in list(paa or []) + [t for p in pages for _, t in p.headings
                                if is_question(t)]:
        key = normalize(q)
        if key and key not in seen_q:
            seen_q.add(key)
            questions.append(q)

    query_tokens = set(content_tokens(query))
    term_counts: Counter = Counter()
    for p in pages:
        for _, text in p.headings:
            for tok in set(content_tokens(text)):
                if tok not in query_tokens:
                    term_counts[tok] += 1
    top_terms = [{"term": t, "pages": c}
                 for t, c in term_counts.most_common(15) if c >= 2]

    titles = [p.title for p in pages if p.title]
    return {
        "query": query,
        "intent": classify_intent(query),
        "competitors": n,
        "word_count": {
            "min": words[0] if words else 0,
            "median": int(statistics.median(words)) if words else 0,
            "max": words[-1] if words else 0,
            "target": _round50(statistics.median(words)) if words else 0,
            "per_page": [{"url": p.url, "words": p.words,
                          "headings": len(p.headings)} for p in pages],
        },
        "titles": {
            "with_query_terms": sum(
                1 for t in titles
                if query_tokens and query_tokens <= set(content_tokens(t))),
            "median_length": int(statistics.median(
                [len(t) for t in titles])) if titles else 0,
            "examples": titles,
        },
        "must_have_sections": must_have,
        "common_sections": common,
        "unique_sections": unique,
        "questions": questions,
        "top_heading_terms": top_terms,
    }


def render_markdown(brief: dict) -> str:
    wc = brief["word_count"]
    lines = [
        f"# Content brief — {brief['query']}",
        "",
        f"- **Search intent:** {brief['intent']}",
        f"- **Competitors analysed:** {brief['competitors']}",
        f"- **Word count:** median {wc['median']} "
        f"(min {wc['min']}, max {wc['max']}) → **target ≈ {wc['target']} words**",
        f"- **Titles:** {brief['titles']['with_query_terms']}/"
        f"{brief['competitors']} contain all query terms; "
        f"median title length {brief['titles']['median_length']} chars",
        "",
        "## Recommended outline (must-have sections)",
        "",
        "Sections present on at least half the ranking pages, in the "
        "order competitors use them:",
        "",
    ]
    outline = sorted(brief["must_have_sections"],
                     key=lambda g: g["median_position"])
    if outline:
        for i, g in enumerate(outline, 1):
            lines.append(f"{i}. **{g['label']}** — on "
                          f"{g['page_count']}/{brief['competitors']} pages")
    else:
        lines.append("_No section appears on half the pages — the SERP "
                     "has no consensus structure; pick your own angle._")
    if brief["common_sections"]:
        lines += ["", "## Also common (consider adding)", ""]
        for g in brief["common_sections"]:
            lines.append(f"- {g['label']} — on {g['page_count']}/"
                         f"{brief['competitors']} pages")
    if brief["questions"]:
        lines += ["", "## Questions to answer (PAA + competitor headings)",
                  ""]
        lines += [f"- {q}" for q in brief["questions"]]
    if brief["top_heading_terms"]:
        lines += ["", "## Recurring heading terms", "",
                  ", ".join(f"{t['term']} ({t['pages']})"
                            for t in brief["top_heading_terms"])]
    if brief["unique_sections"]:
        lines += ["", "## Differentiation ideas (one competitor only)", ""]
        lines += [f"- {g['label']}" for g in brief["unique_sections"][:12]]
    lines += ["", "## Competitor snapshot", "",
              "| Page | Words | Headings |", "| --- | ---: | ---: |"]
    for p in wc["per_page"]:
        lines.append(f"| {p['url']} | {p['words']} | {p['headings']} |")
    lines.append("")
    return "\n".join(lines)
