"""The evidence item contract at the retrieval seam."""

from __future__ import annotations

import pytest
from apps.api.retrieval.evidence_item import EvidenceItem


def test_round_trip_preserves_every_contract_field() -> None:
    item = EvidenceItem(
        node_id="node_article_1318",
        title="Article 1318",
        text="Contracts are perfected by mere consent.",
        snippet="Contracts are perfected",
        score=0.732,
        components={"lex": 0.5, "ident": 0.15, "hier": 0.0, "xref": 0.05, "title": 0.0},
        page_start=1743,
        page_end=1743,
        depth=4,
        position=12,
        identified=True,
    )
    restored = EvidenceItem.from_dict(item.as_dict())
    assert restored == item


def test_as_dict_emits_the_exact_key_set_downstream_reads() -> None:
    item = EvidenceItem(
        node_id="n",
        title="t",
        text="x" * 80,
        snippet="s",
        score=0.2,
    )
    payload = item.as_dict()
    assert set(payload) == {
        "node_id",
        "title",
        "text",
        "snippet",
        "score",
        "components",
        "page_start",
        "page_end",
        "depth",
        "position",
        "identified",
    }


def test_from_dict_survives_the_empty_component_and_none_fields() -> None:
    payload = {
        "node_id": "n",
        "title": "t",
        "text": "body",
        "snippet": "s",
        "score": 0.0,
        "components": {},
        "page_start": None,
        "page_end": None,
        "depth": 0,
        "position": 0,
        "identified": False,
    }
    item = EvidenceItem.from_dict(payload)
    assert item.components == {}
    assert item.page_start is None
    assert item.identified is False


def test_from_dict_coerces_numeric_strings_the_store_returns() -> None:
    payload = {
        "node_id": "n",
        "title": "t",
        "text": "body",
        "snippet": "s",
        "score": "0.5",
        "components": {"lex": "0.25"},
        "page_start": "1743",
        "depth": "3",
        "position": "7",
        "identified": "true",
    }
    item = EvidenceItem.from_dict(payload)
    assert item.score == 0.5
    assert item.components == {"lex": 0.25}
    assert item.page_start == 1743
    assert item.depth == 3
    assert item.position == 7
    assert item.identified is True


def test_from_dict_rejects_a_payload_without_a_node_id() -> None:
    with pytest.raises(KeyError):
        EvidenceItem.from_dict({"title": "t", "text": "body"})


def test_supports_requires_the_score_threshold_and_a_live_signal() -> None:
    below = EvidenceItem(
        node_id="n",
        title="t",
        text="x" * 80,
        snippet="s",
        score=0.10,
        components={"lex": 0.9},
    )
    assert not below.supports(threshold=0.15, identifier_hit=True)

    lex_only = EvidenceItem(
        node_id="n",
        title="t",
        text="x" * 80,
        snippet="s",
        score=0.20,
        components={"lex": 0.9},
    )
    assert lex_only.supports(threshold=0.15, identifier_hit=False)

    silent = EvidenceItem(
        node_id="n",
        title="t",
        text="x" * 80,
        snippet="s",
        score=0.20,
        components={"hier": 1.0},
    )
    assert not silent.supports(threshold=0.15, identifier_hit=False)
    assert silent.supports(threshold=0.15, identifier_hit=True)


def test_supports_ignores_a_negative_component_value() -> None:
    item = EvidenceItem(
        node_id="n",
        title="t",
        text="x" * 80,
        snippet="s",
        score=0.20,
        components={"lex": -1.0},
    )
    assert not item.supports(threshold=0.15, identifier_hit=False)
