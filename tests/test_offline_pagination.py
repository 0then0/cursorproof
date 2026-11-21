"""Offline completeness checks using synthetic pagination data."""

import json
from pathlib import Path

import pytest

from cursorproof.checks import analyze
from cursorproof.models import Trace

FIXTURES = Path(__file__).with_name("fixtures")


@pytest.fixture
def pagination_trace() -> Trace:
    recorded = json.loads((FIXTURES / "synthetic-pagination-trace.json").read_bytes())
    expected_ids = json.loads((FIXTURES / "synthetic-expected-ids.json").read_bytes())
    return Trace.model_validate({**recorded, "oracle": expected_ids, "oracle_ordered": False})


def test_offline_pagination_accepts_each_expected_id_once(pagination_trace: Trace) -> None:
    report = analyze(pagination_trace)

    assert report.exit_code == 0, report.model_dump_json(include={"findings", "errors"})


def test_offline_pagination_reports_missing_and_duplicate_ids(pagination_trace: Trace) -> None:
    # Replace an ID on the second page so the total number of items stays the same.
    pagination_trace.traversals[0].pages[1].items[0].id = 102

    report = analyze(pagination_trace)

    assert report.exit_code == 1, report.model_dump_json(include={"findings", "errors"})
    findings = {finding.code: finding for finding in report.findings}
    assert findings.keys() == {"CP002", "CP003"}
    assert findings["CP003"].item_ids == [103]
    duplicate = findings["CP002"]
    assert duplicate.item_ids == [102]
    assert [(loc.page, loc.position) for loc in duplicate.locations] == [(1, 2), (2, 1)]
