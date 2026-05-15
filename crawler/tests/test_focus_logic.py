"""Tests para focus_logic.py (Story 1.2)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from togga_crawler.focus_logic import (
    DELTA_THRESHOLD_PCT,
    EXTRA_SPIDERS,
    FOCUS_THRESHOLD_PCT,
    compute_focused_spiders,
)


def make_row(tribunal: str, cov: float, full_pass: bool = False, epoch=0):
    return {
        "tribunal": tribunal,
        "coverage_pct": cov,
        "had_full_pass": full_pass,
        "last_run_finished_at_epoch": epoch,
    }


class TestOverallBelowThreshold:
    """Cov overall < 70% — foco em tribunais < 70%."""

    def test_only_low_coverage_tribunais_included(self):
        rows = [
            make_row("STA", 9.5),
            make_row("STJ", 13.9),
            make_row("TRG", 82.3, full_pass=True),
            make_row("TCON", 97.9, full_pass=True),
        ]
        result = compute_focused_spiders(rows, overall_coverage_pct=24.2)
        # TRG e TCON (>70%) saem do focus
        assert "trg" not in result
        assert "tcon" not in result
        assert "sta" in result
        assert "stj" in result
        # Extras sempre presentes
        for s in EXTRA_SPIDERS:
            assert s in result

    def test_ordering_low_coverage_first(self):
        rows = [
            make_row("STJ", 13.9),
            make_row("STA", 9.5),
            make_row("TRP", 17.2),
        ]
        result = compute_focused_spiders(rows, overall_coverage_pct=24.0)
        # STA (9.5) → STJ (13.9) → TRP (17.2)
        non_extras = [s for s in result if s not in EXTRA_SPIDERS]
        assert non_extras == ["sta", "stj", "trp"]

    def test_staleness_breaks_tie(self):
        rows = [
            make_row("A", 20.0, epoch=2000),
            make_row("B", 20.0, epoch=1000),  # mais antigo
            make_row("C", 20.0, epoch=3000),
        ]
        result = compute_focused_spiders(rows, overall_coverage_pct=20.0)
        non_extras = [s for s in result if s not in EXTRA_SPIDERS]
        assert non_extras == ["b", "a", "c"]  # B mais antigo = primeiro


class TestOverallAboveThreshold:
    """Cov overall ≥ 70% — sem foco; mas exclui delta-only."""

    def test_excludes_delta_only_spiders(self):
        rows = [
            make_row("TCON", 97.9, full_pass=True),  # delta-only
            make_row("TC", 92.5, full_pass=True),    # backfill (cov<95)
            make_row("TRG", 82.3, full_pass=False),  # backfill (no full_pass)
        ]
        result = compute_focused_spiders(rows, overall_coverage_pct=85.0)
        non_extras = [s for s in result if s not in EXTRA_SPIDERS]
        assert "tcon" not in non_extras  # delta-only excluído
        assert "tc" in non_extras
        assert "trg" in non_extras

    def test_includes_all_non_delta_above_threshold(self):
        rows = [
            make_row("A", 80.0, full_pass=True),
            make_row("B", 60.0, full_pass=False),
            make_row("C", 99.0, full_pass=True),  # delta-only
        ]
        result = compute_focused_spiders(rows, overall_coverage_pct=75.0)
        non_extras = [s for s in result if s not in EXTRA_SPIDERS]
        assert "a" in non_extras
        assert "b" in non_extras  # incluído mesmo abaixo de 70 quando overall≥70
        assert "c" not in non_extras  # delta-only fora


class TestEdgeCases:
    def test_empty_rows_returns_just_extras(self):
        result = compute_focused_spiders([], overall_coverage_pct=0.0)
        assert result == EXTRA_SPIDERS

    def test_extras_always_last(self):
        rows = [make_row("STA", 9.5)]
        result = compute_focused_spiders(rows, overall_coverage_pct=10.0)
        # extras vêm depois de from-cursor
        for extra in EXTRA_SPIDERS:
            assert result.index(extra) > result.index("sta")

    def test_threshold_exactly_70(self):
        rows = [
            make_row("A", 69.9),
            make_row("B", 70.0),
        ]
        # overall = 70.0 → "≥70%" branch → both included (B + A; A com cov<70 fica incluído porque branch overall-high)
        result = compute_focused_spiders(rows, overall_coverage_pct=70.0)
        non_extras = [s for s in result if s not in EXTRA_SPIDERS]
        assert "a" in non_extras
        assert "b" in non_extras


class TestDeltaOnlyConditions:
    def test_delta_only_requires_both_cov_and_full_pass(self):
        """≥95% mas full_pass=False NÃO é delta-only ainda."""
        rows = [
            make_row("X", 98.0, full_pass=False),  # ainda backfill (Story 1.1 safety)
            make_row("Y", 98.0, full_pass=True),   # delta-only
        ]
        result = compute_focused_spiders(rows, overall_coverage_pct=90.0)
        non_extras = [s for s in result if s not in EXTRA_SPIDERS]
        assert "x" in non_extras  # backfill — entra na lista
        assert "y" not in non_extras  # delta-only — sai da lista
