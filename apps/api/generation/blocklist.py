"""The advice blocklist oracle (CONSTRAINTS.md, architecture.md sec 6).

ONE oracle. The banned phrases live here and nowhere else: the service
enforces them against the generated text and the tests assert against them.
A second copy of the list would be a second rule, and two rules drift.

The prompt does NOT spell the phrases out - CONSTRAINTS.md forbids advice
phrasing IN prompts, so the prompt states the rule as a framing instruction
and this module is where the phrases are known. The prompt module asks this
oracle whether its own text is clean, which keeps that rule honest.

The four phrases are the ones CONSTRAINTS.md names: "you should", "I advise",
"your case", "you must". They are matched case-insensitively and must appear
as whole words, so surrounding punctuation and quoting do not hide them
(``"you should"`` trips) and a longer word that merely contains one does not
(``yourcases`` does not).
"""

from __future__ import annotations

import re

ADVICE_PHRASES: frozenset[str] = frozenset({"you should", "I advise", "your case", "you must"})


def _pattern(phrase: str) -> re.Pattern[str]:
    words = [re.escape(word) for word in phrase.split()]
    return re.compile(
        r"\b" + r"\s+".join(words) + r"(?:n'?t|n)?s?\b", re.IGNORECASE
    )


_MATCHERS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (phrase, _pattern(phrase)) for phrase in sorted(ADVICE_PHRASES)
)


def find_advice(text: str) -> list[str]:
    if not text:
        return []
    hits: list[tuple[int, str]] = []
    for phrase, pattern in _MATCHERS:
        match = pattern.search(text)
        if match is not None:
            hits.append((match.start(), phrase))
    hits.sort()
    return [phrase for _position, phrase in hits]


def contains_advice(text: str) -> bool:
    return bool(find_advice(text))
