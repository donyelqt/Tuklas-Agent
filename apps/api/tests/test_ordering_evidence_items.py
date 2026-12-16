"""The ordering key reads both shapes at the seam, and the two must agree.

`scoring.evidence_rank_key` takes a typed `EvidenceItem` or an evidence
payload. The payload branch coerces a stored null score to 0.0, so a legacy
run row sorts instead of crashing. The typed branch read the same value with
bare `float()`.
"""

from __future__ import annotations

import pytest
from apps.api.retrieval.evidence_item import EvidenceItem
from apps.api.retrieval.scoring import evidence_rank_key


def _payload(score: float | str | None) -> dict[str, object]:
    return {
        "node_id": "n1",
        "title": "Article 1",
        "text": "body",
        "snippet": "body",
        "score": score,
        "identified": False,
    }


def _typed(score: float | str | None) -> EvidenceItem:
    return EvidenceItem.from_dict(_payload(score))


@pytest.mark.parametrize("score", [0.5, 0, None, "0.5", 1])
def test_typed_and_payload_branch_agree(score: float | str | None) -> None:
    assert evidence_rank_key(_typed(score)) == evidence_rank_key(_payload(score))


def test_null_score_does_not_raise_on_a_typed_item() -> None:
    key = evidence_rank_key(_typed(None))
    assert key[1] == -0.0


def test_a_bad_score_raises_on_both_branches() -> None:
    with pytest.raises((TypeError, ValueError)):
        evidence_rank_key(_typed("bad"))
    with pytest.raises((TypeError, ValueError)):
        evidence_rank_key(_payload("bad"))
