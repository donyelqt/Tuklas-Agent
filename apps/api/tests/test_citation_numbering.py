"""Pin the citation numbering contract that the extraction must not break.

`prompt_numbers` in generation/service.py maps a part's node id to the number
the prompt showed for that part. The prompt numbers every part, so a part the
helper skips must still consume its number. This probe asserts the numbering on
a parts list that contains one part with no node id in the middle.
"""

from __future__ import annotations

from apps.api.generation.citations import assemble_citations
from apps.api.generation.prompts import render_prompt


def _part(node_id: str, text: str) -> dict:
    return {
        "node_id": node_id,
        "text": text,
        "score": 0.5,
        "page_start": 1,
        "page_end": 2,
        "gate": False,
    }


PARTS = [_part("node_a", "alpha"), _part("", "no id"), _part("node_c", "gamma")]

EVIDENCE = {
    "kept": [
        {
            "node_id": "node_a",
            "title": "t",
            "text": "alpha",
            "snippet": "alpha",
            "score": 0.5,
            "components": {"lex": 1.0},
            "page_start": 1,
            "page_end": 2,
            "depth": 1,
            "position": 0,
            "identified": False,
        },
        {
            "node_id": "node_c",
            "title": "t",
            "text": "gamma",
            "snippet": "gamma",
            "score": 0.5,
            "components": {"lex": 1.0},
            "page_start": 3,
            "page_end": 4,
            "depth": 1,
            "position": 2,
            "identified": False,
        },
    ],
    "insufficient": False,
    "gate": {"threshold": 0.15, "node_ids": [], "per_question": {}},
}


def test_the_prompt_numbers_every_part_including_one_without_an_id() -> None:
    prompt = render_prompt({"parts": PARTS}, "q", ["q"], disclaimer="d")
    assert "[1] node_id: node_a" in prompt
    assert "[2] node_id: " in prompt
    assert "[3] node_id: node_c" in prompt


def test_a_citation_number_is_the_number_the_prompt_showed() -> None:
    citations = assemble_citations(PARTS, EVIDENCE)
    by_node = {c["node_id"]: c["n"] for c in citations}
    assert by_node == {"node_a": 1, "node_c": 3}


def test_the_prompt_and_the_citations_agree_on_which_number_is_which_node() -> None:
    prompt = render_prompt({"parts": PARTS}, "q", ["q"], disclaimer="d")
    citations = assemble_citations(PARTS, EVIDENCE)
    for citation in citations:
        assert f"[{citation['n']}] node_id: {citation['node_id']}" in prompt
