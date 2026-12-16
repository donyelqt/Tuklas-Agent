"""The evidence item that crosses the retrieval seam (architecture.md sec 2).

``select_evidence`` owns the ``ScoredNode`` -> payload boundary, so everything
downstream sees ``EvidenceItem`` rather than a loose dict. Its fields are the
contract: the agent, ``build_context``, the citations assembler and the tool log
all read these names. A dataclass rather than a dict means a rename or a
removed field fails the type checker instead of silently returning a default at
every read site.

The runtime shape stays a mapping, because the payload is serialised into the
ask event stream, the run store, and the judge prompt. ``as_dict`` is the one
place that mapping is produced, and ``from_dict`` is the one place it is read
back; no other module touches the keys.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def _optional_page(value: Any) -> int | None:
    if value is None:
        return None
    return int(value)


@dataclass(frozen=True)
class EvidenceItem:
    node_id: str
    title: str
    text: str
    snippet: str
    score: float
    components: dict[str, float] = field(default_factory=dict)
    page_start: int | None = None
    page_end: int | None = None
    depth: int = 0
    position: int = 0
    identified: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "title": self.title,
            "text": self.text,
            "snippet": self.snippet,
            "score": self.score,
            "components": dict(self.components),
            "page_start": self.page_start,
            "page_end": self.page_end,
            "depth": self.depth,
            "position": self.position,
            "identified": self.identified,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EvidenceItem:
        components = data.get("components") or {}
        page_start = _optional_page(data.get("page_start"))
        page_end = _optional_page(data.get("page_end"))
        return cls(
            node_id=str(data["node_id"]),
            title=str(data.get("title", "")),
            text=str(data.get("text", "")),
            snippet=str(data.get("snippet", "")),
            score=float(data.get("score", 0.0) or 0.0),
            components={str(k): float(v) for k, v in dict(components).items()},
            page_start=page_start,
            page_end=page_end,
            depth=int(data.get("depth", 0) or 0),
            position=int(data.get("position", 0) or 0),
            identified=bool(data.get("identified", False)),
        )

    def supports(self, *, threshold: float, identifier_hit: bool) -> bool:
        components = self.components
        return self.score >= threshold and (
            float(components.get("lex", 0.0)) > 0.0 or identifier_hit
        )
