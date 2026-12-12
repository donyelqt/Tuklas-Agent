"""The shared correctness scorer (evaluation.md §3).

One scorer, used by BOTH arms, on the SAME threshold:

    a claim is matched when the case-folded, punctuation-stripped answer
    CONTAINS the claim as a substring, OR when RapidFuzz's
    ``token_set_ratio`` against the claim is >= 85.

The threshold is a CONSTANT of this module, and the run config records it
(``fuzzy_threshold``), so a run can name the number its metrics were
computed with. The scorer is deliberately the only place the string
comparison lives: a second copy in the judge, or in the report writer,
would be a second rule that could drift from this one.

Why two rules and not one. The substring rule is exact and cheap, and it
catches a claim the answer quotes verbatim. The fuzzy rule catches a claim
the answer paraphrases, which is the common case for a statute: "consent of
the contracting parties" and "the consent of the parties" are the same
claim. The fuzzy rule alone would be enough, but the substring rule makes
the common case exact, and the OR of the two is strictly more permissive
than either alone — which is the right direction for a metric that should
not punish a correct answer for a wording difference.

**The same rule is also the MECHANICAL half of the citation check**
(evaluation.md §4: "cited ids exist + support the attached claim"). The
support check asks whether a cited node's text supports the SENTENCE the
answer attached the citation to, and it asks it with exactly this rule and
this threshold. Reusing the one comparison keeps the harness's two string
rules in one place: a second, slightly different rule for the citation
check would make the two metrics disagree about what "the same words"
means, and a reader would not know which one a number came from.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from rapidfuzz import fuzz

DEFAULT_FUZZY_THRESHOLD = 85

_PUNCTUATION_RE = re.compile(r"[^\w\s]", re.UNICODE)

_WHITESPACE_RE = re.compile(r"\s+")


def normalize(text: str) -> str:
    folded = text.casefold()
    without_punctuation = _PUNCTUATION_RE.sub(" ", folded)
    return _WHITESPACE_RE.sub(" ", without_punctuation).strip()


def token_set_ratio(claim: str, haystack: str) -> float:
    """RapidFuzz's ``token_set_ratio`` between a claim and a haystack.

    The score is 0.0 for an empty claim, so an empty claim never matches
    anything: a claim list with an empty entry would otherwise score a
    free match for every answer.
    """
    normalized_claim = normalize(claim)
    if not normalized_claim:
        return 0.0
    return float(fuzz.token_set_ratio(normalized_claim, normalize(haystack)))


def claim_matches(claim: str, haystack: str, *, threshold: int = DEFAULT_FUZZY_THRESHOLD) -> bool:
    normalized_claim = normalize(claim)
    if not normalized_claim:
        return False
    normalized_haystack = normalize(haystack)
    if normalized_claim in normalized_haystack:
        return True
    return token_set_ratio(claim, haystack) >= threshold


def matched_claims(
    claims: list[str], haystack: str, *, threshold: int = DEFAULT_FUZZY_THRESHOLD
) -> list[str]:
    return [claim for claim in claims if claim_matches(claim, haystack, threshold=threshold)]


def claim_fraction(
    claims: list[str], haystack: str, *, threshold: int = DEFAULT_FUZZY_THRESHOLD
) -> float:
    """The fraction of ``claims`` matched by ``haystack``.

    Zero claims score 0.0, not 1.0. A question with no expected claims has
    nothing to be correct about, and scoring it as perfect would inflate
    the correctness aggregate with rows that were never scored.
    """
    if not claims:
        return 0.0
    hits = len(matched_claims(claims, haystack, threshold=threshold))
    return hits / len(claims)


_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])")

_MARKER_RE = re.compile(r"\[(\d+)(?:\s*-\s*(\d+))?\]")

MAX_MARKERS_PER_SENTENCE = 32


@dataclass(frozen=True)
class CitationClaim:
    """One citation claim: a marker and the sentence that carries it.

    ``marker`` is the citation NUMBER the answer wrote (``[3]`` -> 3), not
    a position in a list. The number is what the prompt showed the model
    (generation/prompts.py numbers the rendered evidence from 1), so the
    number is what the answer's marker means.
    """

    marker: int
    sentence: str


def split_sentences(text: str) -> list[str]:
    """The sentences of a text, by the one splitter this harness uses.

    The splitter is exported because the sentence is the unit of the judge,
    of the citation check and of the v2 verification: a second splitter
    would let the same answer be segmented two ways, and a sentence one
    measure sees would be a sentence another measure does not.
    """
    if not text:
        return []
    return [part.strip() for part in _SENTENCE_RE.split(text) if part.strip()]


def citation_markers(text: str) -> list[int]:
    """The citation numbers a text names, with a range expanded.

    ``[3]`` names 3 and ``[1-5]`` names 1, 2, 3, 4 and 5, because a range
    marker attaches the sentence to EVERY node in it.
    """
    markers: list[int] = []
    for match in _MARKER_RE.finditer(text):
        first = int(match.group(1))
        last = int(match.group(2)) if match.group(2) else first
        if last < first:
            first, last = last, first
        markers.extend(range(first, last + 1))
    return markers


def strip_citation_markers(text: str) -> str:
    return _MARKER_RE.sub(" ", text).strip()


def split_citation_claims(answer_markdown: str) -> list[CitationClaim]:
    claims: list[CitationClaim] = []
    for sentence in split_sentences(answer_markdown):
        markers = citation_markers(sentence)
        if not markers:
            continue
        if len(markers) > MAX_MARKERS_PER_SENTENCE:
            continue
        text = strip_citation_markers(sentence)
        if not text:
            continue
        for marker in markers:
            claims.append(CitationClaim(marker=marker, sentence=text))
    return claims


def citation_supports(
    sentence: str, node_text: str, *, threshold: int = DEFAULT_FUZZY_THRESHOLD
) -> bool:
    if not node_text.strip():
        return False
    return claim_matches(sentence, node_text, threshold=threshold)


__all__ = [
    "DEFAULT_FUZZY_THRESHOLD",
    "CitationClaim",
    "MAX_MARKERS_PER_SENTENCE",
    "citation_markers",
    "citation_supports",
    "claim_fraction",
    "claim_matches",
    "matched_claims",
    "normalize",
    "split_citation_claims",
    "split_sentences",
    "strip_citation_markers",
    "token_set_ratio",
]
