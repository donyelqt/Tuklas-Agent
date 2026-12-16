"""The agent's inspected-node eligibility, against retrieval's rule."""

from __future__ import annotations

from apps.api.agent.tools import _evidence_eligible
from apps.api.retrieval.api import EVIDENCE_MIN_TEXT_CHARS, evidence_eligible


def test_the_agent_applies_the_same_length_floor_and_page_rule() -> None:
    long_text = "x" * EVIDENCE_MIN_TEXT_CHARS
    assert _evidence_eligible({"text": long_text, "page_start": 100})
    assert not _evidence_eligible({"text": "short", "page_start": 100})
    assert not _evidence_eligible({"text": long_text, "page_start": None})


def test_the_agent_passes_the_flag_when_the_payload_carries_it() -> None:
    node = {
        "text": "x" * 20,
        "page_start": 100,
        "identified": True,
    }
    assert _evidence_eligible(node)


def test_both_implementations_agree_on_every_shape() -> None:
    cases: list[dict[str, object]] = [
        {"text": "x" * 80, "page_start": 100, "identified": False},
        {"text": "x" * 80, "page_start": None, "identified": False},
        {"text": "x" * 20, "page_start": 100, "identified": False},
        {"text": "x" * 20, "page_start": 100, "identified": True},
        {"text": "", "page_start": 100, "identified": False},
    ]
    for node in cases:
        text = str(node.get("text", ""))
        page_start = node.get("page_start")
        page = None if page_start is None else int(str(page_start))
        assert _evidence_eligible(node) == evidence_eligible(
            text, page, bool(node.get("identified", False))
        ), f"diverged on {node}"
