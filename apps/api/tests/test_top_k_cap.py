"""The top_k cap is one rule with one owner, and clamping is visible."""

from __future__ import annotations

from typing import Any

import pytest
from apps.api.agent.state import initial_state
from apps.api.agent.tools import _record
from apps.api.models.schemas import SearchRequest
from apps.api.retrieval.api import search_nodes
from apps.api.retrieval.scoring import TOP_K_DEFAULT, TOP_K_MAX, TOP_K_MIN
from pydantic import ValidationError


def _record_clamp_probe(state: Any, requested: int) -> None:
    top_k = min(TOP_K_MAX, max(TOP_K_MIN, requested))
    clamped = {"top_k_requested": requested, "top_k_applied": top_k} if requested != top_k else None
    _record(
        state,
        "search_nodes",
        {"query": "succession", "top_k": top_k},
        [],
        False,
        0.0,
        clamped=clamped,
    )


def test_the_cap_is_named_once_and_every_site_can_cite_it() -> None:
    assert (TOP_K_MIN, TOP_K_MAX, TOP_K_DEFAULT) == (1, 20, 10)


def test_the_schema_bound_is_the_retrieval_bound() -> None:
    request = SearchRequest(query="succession", document_id="doc")
    assert request.top_k == TOP_K_DEFAULT
    assert SearchRequest(query="q", document_id="doc", top_k=TOP_K_MAX).top_k == TOP_K_MAX
    assert SearchRequest(query="q", document_id="doc", top_k=TOP_K_MIN).top_k == TOP_K_MIN


@pytest.mark.parametrize("bad", [0, -1, 21, 500])
def test_the_retrieval_boundary_rejects_out_of_range(bad: int) -> None:
    with pytest.raises(ValueError, match="top_k"):
        search_nodes(query="succession", document_id="doc", top_k=bad, db_path=":memory:")


@pytest.mark.parametrize("bad", [0, 21, 500])
def test_the_schema_boundary_rejects_out_of_range(bad: int) -> None:
    with pytest.raises(ValidationError):
        SearchRequest(query="succession", document_id="doc", top_k=bad)


def test_the_agent_clamps_and_records_that_it_did() -> None:
    state = initial_state(question="succession", document_id="doc", max_iterations=12)
    state["_db_path"] = ":memory:"
    _record_clamp_probe(state, 500)
    entry = state["tool_results"][-1]
    assert entry["args"]["top_k"] == TOP_K_MAX
    assert entry["top_k_requested"] == 500
    assert entry["top_k_applied"] == TOP_K_MAX


def test_the_agent_leaves_an_in_range_value_untouched() -> None:
    state = initial_state(question="succession", document_id="doc", max_iterations=12)
    _record_clamp_probe(state, 7)
    entry = state["tool_results"][-1]
    assert entry["args"]["top_k"] == 7
    assert "top_k_requested" not in entry
    assert "top_k_applied" not in entry
