"""Text normalization, question detection and search-intent rules.

Works for English and Persian queries/headings: Arabic Yeh/Kaf are folded
to their Persian forms, tatweel and Arabic diacritics are dropped, and
Persian/Arabic-Indic digits become ASCII, so the same heading written two
ways still groups together.
"""
from __future__ import annotations

import re
import unicodedata

_FOLD = {
    "ي": "ی", "ك": "ک", "ة": "ه", "ؤ": "و", "إ": "ا", "أ": "ا",
    "ٱ": "ا", "ٰ": "", "ـ": "", "‌": " ", " ": " ",
}
for _i in range(10):
    _FOLD[chr(0x06F0 + _i)] = str(_i)   # Persian digits ۰-۹
    _FOLD[chr(0x0660 + _i)] = str(_i)   # Arabic-Indic digits ٠-٩

STOPWORDS = {
    # English
    "a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "with",
    "how", "what", "why", "when", "which", "is", "are", "do", "does",
    "you", "your", "best", "guide", "complete", "ultimate", "top",
    "should", "often", "can", "will",
    # Persian
    "و", "در", "به", "از", "که", "را", "با", "برای", "چگونه", "چطور",
    "چیست", "چرا", "بهترین", "راهنمای", "کامل", "آموزش",
}

_QUESTION_STARTS = (
    "how", "what", "why", "when", "where", "which", "who", "can", "do",
    "does", "is", "are", "should",
    "چگونه", "چطور", "چرا", "چه", "چیست", "کی", "کجا", "آیا", "چقدر",
    "کدام",
)

_INTENT_RULES = [
    ("transactional", (
        "buy", "price", "order", "discount", "coupon", "deal", "shop",
        "خرید", "قیمت", "سفارش", "تخفیف", "کد تخفیف", "فروش",
    )),
    ("commercial", (
        "best", "top", "review", "vs", "versus", "compare", "comparison",
        "alternative", "بهترین", "بررسی", "مقایسه", "نقد",
    )),
    ("navigational", (
        "login", "sign in", "official site", "ورود", "سایت رسمی",
    )),
    ("informational", (
        "how", "what", "why", "guide", "tutorial", "meaning",
        "چگونه", "چطور", "چیست", "آموزش", "راهنما", "معنی",
    )),
]


def normalize(text: str) -> str:
    """Fold a string to a comparable form (case, script variants, space)."""
    text = unicodedata.normalize("NFC", text or "")
    text = "".join(_FOLD.get(ch, ch) for ch in text)
    text = re.sub(r"[ً-ٰٟ]", "", text)          # Arabic diacritics
    text = text.lower()
    text = re.sub(r"[^\w\s؟?]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def tokens(text: str) -> list[str]:
    return normalize(text).replace("؟", " ").replace("?", " ").split()


def content_tokens(text: str) -> list[str]:
    """Tokens minus stopwords — the identity of a heading for grouping."""
    return [t for t in tokens(text) if t not in STOPWORDS and len(t) > 1]


def word_count(text: str) -> int:
    return len(tokens(text))


def is_question(text: str) -> bool:
    t = (text or "").strip()
    if t.endswith(("?", "؟")):
        return True
    norm = normalize(t)
    if re.match(r"(how|when|what|where) to\b", norm):
        return False   # "How to choose…" is a heading, not a question
    return any(norm == s or norm.startswith(s + " ")
               for s in _QUESTION_STARTS)


def classify_intent(query: str) -> str:
    """Rule-based intent: transactional > commercial > navigational >
    informational. A query with no signal defaults to informational."""
    norm = " " + normalize(query) + " "
    for intent, signals in _INTENT_RULES:
        for sig in signals:
            if f" {normalize(sig)} " in norm or norm.strip().startswith(
                    normalize(sig) + " "):
                return intent
    return "informational"
