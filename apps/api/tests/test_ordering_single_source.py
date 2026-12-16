"""The ordering rule is stated once and four call sites share it.

``evidence_rank_key`` is the single source of the emit order (scoring.py's
docstring says so) and ``_sort_key`` in context.py must produce the same
sequence for the same items. ``_evict_key`` is the deliberate inverse, fed to
``min()`` so overflow drops the weakest part first.
"""

from __future__ import annotations

import pytest
from apps.api.retrieval.context import _evict_key, _sort_key
from apps.api.retrieval.evidence_item import EvidenceItem
from apps.api.retrieval.scoring import evidence_rank_key

ORDER = [
    ("identified-node", 0.90, 1, 4, True),
    ("deep-tie", 0.90, 3, 1, False),
    ("shallow-tie", 0.90, 1, 1, False),
    ("mid-score", 0.70, 2, 2, False),
    ("late-position", 0.70, 2, 9, False),
    ("low-score", 0.20, 1, 1, False),
    ("identified-low", 0.10, 1, 1, True),
]


def _items() -> list[EvidenceItem]:
    return [
        EvidenceItem(
            node_id=node_id,
            title=node_id,
            text=node_id,
            snippet=node_id,
            score=score,
            depth=depth,
            position=position,
            identified=identified,
        )
        for node_id, score, depth, position, identified in ORDER
    ]


def test_sort_key_matches_evidence_rank_key_on_typed_items() -> None:
    items = _items()
    by_rank = sorted(items, key=evidence_rank_key)
    by_sort = sorted(items, key=_sort_key)
    assert [i.node_id for i in by_rank] == [i.node_id for i in by_sort]


def test_sort_key_matches_evidence_rank_key_on_mappings() -> None:
    items = _items()
    payloads = [item.as_dict() for item in items]
    by_rank = sorted(payloads, key=evidence_rank_key)
    by_sort = sorted(payloads, key=_sort_key)
    assert [p["node_id"] for p in by_rank] == [p["node_id"] for p in by_sort]


def test_evict_key_picks_the_weakest_part_under_min() -> None:
    item = min(_items(), key=_evict_key)
    assert item.node_id == "identified-low"


def test_evict_key_breaks_a_score_tie_on_the_deepest_then_latest_position() -> None:
    tie = [
        item
        for item in _items()
        if item.node_id in {"deep-tie", "shallow-tie", "late-position", "mid-score"}
    ]
    victim = min(tie, key=_evict_key)
    assert victim.node_id == "late-position"


def test_identified_leads_the_emit_order_regardless_of_score() -> None:
    ranked = sorted(_items(), key=_sort_key)
    assert ranked[0].node_id == "identified-node"


@pytest.mark.parametrize("score", [None])
def test_absent_score_does_not_raise_the_sort(score: object) -> None:
    """``evidence_rank_key`` reads a stored ``score: None`` as 0.0 (scoring.py:207).

    ``_sort_key`` claimed the same ordering but raised instead, so a legacy
    stored row with no score crashed the context builder while the retrieval
    ranking tolerated it.
    """
    payload = {
        "node_id": "x",
        "text": "body",
        "page_start": 1,
        "score": score,
        "heading_path": "",
        "document_id": "d",
    }
    assert sorted([payload], key=_sort_key)[0]["node_id"] == "x"
    assert sorted([payload], key=evidence_rank_key)[0]["node_id"] == "x"
