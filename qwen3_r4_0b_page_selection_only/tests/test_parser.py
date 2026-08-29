from __future__ import annotations

import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r40b.parser import parse_select


def test_accepts_only_declared_tolerance():
    assert parse_select("SELECT: P1").selected_ranks == [1]
    assert parse_select(" select: p1, P4, p5  ").selected_ranks == [1, 4, 5]
    assert parse_select("SELECT: P2,P3").success


def test_rejects_count_duplicates_and_invalid_ranks():
    for raw in ("SELECT:", "SELECT: P1,P2,P3,P4", "SELECT: P1,P1", "SELECT: P0", "SELECT: P6"):
        assert not parse_select(raw).success


def test_rejects_explanation_extra_fields_and_multiple_lines():
    for raw in (
        "SELECT: P1 because it is relevant",
        "SELECT: P1\nANSWER: 42",
        "SELECT: P1\nSELECT: P2",
        "```\nSELECT: P1\n```",
        "PAGES: P1",
        "SELECT: page 1",
    ):
        assert not parse_select(raw).success


def test_no_semantic_repairs():
    parsed = parse_select("SELECT: P1,P1")
    assert not parsed.success
    assert parsed.semantic_repairs == 0
