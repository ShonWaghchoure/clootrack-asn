"""Detect meaningless / unclassifiable review text → NONE.

Rule (documented):
A review is NONE when, after Unicode normalization and trim, it has no
actionable customer feedback. Specifically any of:
  1. Empty or whitespace-only
  2. Only punctuation / symbols / underscores
  3. Emoji / emoticon only (no letters or digits)
  4. Very short (<= 3 chars) after stripping non-alnum
  5. Known filler tokens (ok, hmm, asdf, etc.) with no other content
  6. Nonsense: mostly consonants / keyboard-smash with no spaces and len < 16
"""

from __future__ import annotations

import re
import unicodedata

_FILLER = frozenset(
    {
        "ok",
        "okay",
        "k",
        "kk",
        "hmm",
        "hmmm",
        "meh",
        "idk",
        "lol",
        "lmao",
        "asdf",
        "asdfgh",
        "qwerty",
        "test",
        "testing",
        "n/a",
        "na",
        "none",
        "nil",
        "...",
        "..",
        ".",
        "-",
        "--",
        "hi",
        "hello",
        "thanks",
        "thank you",
        "great",
        "nice",
        "good",
    }
)

_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U00002700-\U000027BF"
    "\U0001F600-\U0001F64F"
    "\U00002600-\U000026FF"
    "]+",
    flags=re.UNICODE,
)


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text or "").strip()


def is_unclassifiable(text: str) -> bool:
    raw = _normalize(text)
    if not raw:
        return True

    # Emoji-only / symbol-only
    without_emoji = _EMOJI_RE.sub("", raw).strip()
    letters_digits = re.sub(r"[^\w]", "", without_emoji, flags=re.UNICODE)
    # Remove underscores counted as word chars for smash detection
    alnum = re.sub(r"[\W_]+", "", without_emoji, flags=re.UNICODE)

    if not alnum:
        return True

    lowered = re.sub(r"\s+", " ", without_emoji.lower()).strip()
    if lowered in _FILLER:
        return True

    # A URL, phone number, or standalone order/reference code is not review content.
    if re.search(r"https?://|www\.", lowered):
        remainder = re.sub(r"https?://\S+|www\.\S+", "", lowered).strip()
        if not remainder:
            return True
    if re.fullmatch(r"(?:\+?\d[\d\s-]{5,}\d)", lowered):
        return True

    # Repeated-character spam and long single-character runs.
    if re.fullmatch(r"(.)\1{4,}", alnum):
        return True

    if len(alnum) <= 3 and lowered in _FILLER | {alnum.lower()}:
        return True

    if len(alnum) <= 2:
        return True

    # Keyboard smash: no spaces, short, few vowels
    if " " not in lowered and len(alnum) < 16:
        vowels = sum(1 for c in alnum.lower() if c in "aeiou")
        if vowels <= 1 and not any(tok in lowered for tok in ("app", "food", "bad", "good")):
            return True

    return False
