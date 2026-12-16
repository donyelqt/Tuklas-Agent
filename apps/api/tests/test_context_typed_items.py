"""``build_context`` reads ``kept`` entries as ``EvidenceItem``.

The seam is dual: producers hand over ``EvidenceItem`` instances, while legacy
persisted run records and run-store rehydration hand over plain mappings. The
builder must accept both and emit the same part payload either way.
"""

from __future__ import annotations

import pytest
from apps.api.retrieval.context import build_context
from apps.api.retrieval.evidence_item import EvidenceItem

GATE = {"threshold": 0.15, "node_ids": [], "per_question": {}}


def _item(
    node_id: str,
    text: str,
    score: float,
    *,
    identified: bool = False,
    depth: int = 1,
    position: int = 0,
) -> EvidenceItem:
    return EvidenceItem(
        node_id=node_id,
        title=node_id,
        text=text,
        snippet=text,
        score=score,
        depth=depth,
        position=position,
        identified=identified,
    )


def _as_dict(item: EvidenceItem) -> dict:
    return item.as_dict()


def _evidence(kept: list) -> dict:
    return {"kept": kept, "insufficient": False, "gate": GATE}


def test_context_reads_evidence_items() -> None:
    kept = [_item(f"probe-{i}", "x" * 40, round(0.9 - 0.1 * i, 2)) for i in range(3)]
    ctx = build_context(_evidence(kept), budget_chars=12000)

    assert set(ctx) == {"parts", "total_chars", "context_truncated"}
    assert ctx["context_truncated"] is False
    assert ctx["total_chars"] == 120
    assert [p["node_id"] for p in ctx["parts"]] == ["probe-0", "probe-1", "probe-2"]
    assert all(set(p) == {"node_id", "text", "score"} for p in ctx["parts"])
    assert [p["text"] for p in ctx["parts"]] == ["x" * 40] * 3


def test_context_reads_plain_dicts_the_same_way() -> None:
    """A mapping payload must produce the identical output dict."""
    typed = [_item(f"probe-{i}", "y" * 30, round(0.8 - 0.1 * i, 2)) for i in range(3)]
    loose = [_as_dict(item) for item in typed]

    assert build_context(_evidence(loose), budget_chars=12000) == build_context(
        _evidence(typed), budget_chars=12000
    )

    parts = build_context(_evidence(loose), budget_chars=12000)["parts"]
    assert [p["node_id"] for p in parts] == ["probe-0", "probe-1", "probe-2"]


def test_context_reads_a_mixed_kept_list() -> None:
    typed = [
        _item("probe-a", "x" * 20, 0.9),
        _item("probe-b", "y" * 20, 0.5, identified=True),
    ]
    loose = [_as_dict(_item("probe-c", "z" * 20, 0.7))]

    ctx = build_context(_evidence([typed[0], loose[0], typed[1]]), budget_chars=12000)

    assert [p["node_id"] for p in ctx["parts"]] == ["probe-b", "probe-a", "probe-c"]
    assert ctx["total_chars"] == 60


def test_context_ignores_entries_that_are_not_items() -> None:
    loose = [
        "not-an-item",
        None,
        {"title": "no node id", "text": "body"},
        _as_dict(_item("probe-ok", "x" * 10, 0.4)),
    ]
    ctx = build_context(_evidence(loose), budget_chars=12000)

    assert [p["node_id"] for p in ctx["parts"]] == ["probe-ok"]


def test_dict_text_falls_back_to_snippet() -> None:
    """The old reader tried ``text`` then ``snippet``; that fallback survives."""
    kept = [{"node_id": "probe-snip", "snippet": "s" * 12, "score": 0.3}]
    ctx = build_context(_evidence(kept), budget_chars=12000)

    assert ctx["parts"][0]["text"] == "s" * 12
    assert ctx["total_chars"] == 12


def test_negative_budget_raises_value_error() -> None:
    with pytest.raises(ValueError):
        build_context(_evidence([_as_dict(_item("probe-a", "x", 0.9))]), budget_chars=-1)


def test_truncation_protects_the_identified_node() -> None:
    """The identified provision has the LOWEST score, so eviction by score alone
    drops it first; protection must keep it in the emitted parts."""
    identified_text = "n" * 100
    kept = [
        _item("probe-a", "x" * 100, 0.9),
        _item("probe-b", "y" * 100, 0.8),
        _item("probe-named", identified_text, 0.1, identified=True),
    ]

    ctx = build_context(_evidence(kept), budget_chars=150)

    assert ctx["context_truncated"] is True
    kept_ids = [p["node_id"] for p in ctx["parts"]]
    assert kept_ids == ["probe-named"]
    assert ctx["parts"][0]["text"] == identified_text
    assert ctx["total_chars"] == 100


def test_identified_node_is_evicted_without_the_flag() -> None:
    """The control: with the flag dropped the named node is gone, so the
    protection test above fails if the flag stops being read."""
    kept = [
        _item("probe-a", "x" * 100, 0.9),
        _item("probe-b", "y" * 100, 0.8),
        _item("probe-named", "n" * 100, 0.1),
    ]

    ctx = build_context(_evidence(kept), budget_chars=150)

    assert [p["node_id"] for p in ctx["parts"]] == ["probe-a"]
    assert "probe-named" not in [p["node_id"] for p in ctx["parts"]]
