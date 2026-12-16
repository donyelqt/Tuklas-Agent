"""The report JSON must name the run that produced it.

The runner resolves `config`, `dataset_snapshot` and `evaluation_id` when it
renders the text report, and the store persists all three in the run row.
The JSON artifact carried `aggregates` alone, so a reader of `v1-dev.json`
could not tell which config or split produced the numbers in it. AGENTS.md
forbids a metric without provenance, and docs/TODO.md gate 5 makes the parity
rule binding, so the config identity a run was measured under has to survive
into the JSON the way it survives into the other two artifacts.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from apps.api.evaluation import run_eval

FIXTURE_CONFIG = (
    Path(__file__).resolve().parents[1] / "evaluation" / "fixtures" / "example-run-config.json"
)


def _aggregates() -> dict[str, Any]:
    return {
        "arms": {"tuklas": {"retrieval": {"overall": {"recall@5": 0.7}}}},
        "n_questions": 24,
        "n_arms": 2,
        "spot_check": {"performed": False},
    }


def _outcome() -> dict[str, Any]:
    return {
        "evaluation_id": "eval_provenance_json01",
        "config": json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8")),
        "aggregates": _aggregates(),
    }


@pytest.fixture()
def dataset() -> Any:
    from apps.api.evaluation import dataset as dataset_module

    return dataset_module.Dataset(
        name="v1-dev",
        snapshot_id="v1-dev",
        seed=42,
        questions=[],
    )


def _write_json(outcome: dict[str, Any], path: Path, dataset: Any) -> dict[str, Any]:
    run_eval._write_report_json(path, outcome, dataset)
    return dict(json.loads(path.read_text(encoding="utf-8")))


def test_the_written_json_keeps_every_aggregate_key(tmp_path: Path, dataset: Any) -> None:
    written = _write_json(_outcome(), tmp_path / "r.json", dataset)
    assert written["n_questions"] == 24
    assert written["n_arms"] == 2
    assert set(written["arms"]) == {"tuklas"}
    assert written["spot_check"] == {"performed": False}


def test_the_written_json_names_the_config_that_produced_it(tmp_path: Path, dataset: Any) -> None:
    outcome = _outcome()
    written = _write_json(outcome, tmp_path / "r.json", dataset)
    assert written["config_id"] == outcome["config"]["config_id"]
    assert written["dataset_snapshot"] == "v1-dev"
    assert written["evaluation_id"] == "eval_provenance_json01"


def test_the_config_id_matches_the_committed_fixture(tmp_path: Path, dataset: Any) -> None:
    written = _write_json(_outcome(), tmp_path / "r.json", dataset)
    assert written["config_id"] == "cfg_7894408776a9e557"
