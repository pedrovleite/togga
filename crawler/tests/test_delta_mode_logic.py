"""Tests para a decisão de cursor mode (Story 1.1)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from togga_crawler.delta_mode_logic import (
    DEFAULT_LOOKBACK_BUFFER,
    compute_cursor_mode,
)


class TestBackfillMode:
    def test_below_threshold(self):
        cursor_start, mode = compute_cursor_mode(
            last_start=50_000,
            coverage_pct=80.0,
            had_full_pass=False,
        )
        assert cursor_start == 50_000
        assert mode == "backfill"

    def test_coverage_just_below_95(self):
        cursor_start, mode = compute_cursor_mode(
            last_start=85_000,
            coverage_pct=94.9,
            had_full_pass=True,
        )
        assert cursor_start == 85_000
        assert mode == "backfill"

    def test_universe_unknown_forces_backfill(self):
        cursor_start, mode = compute_cursor_mode(
            last_start=89_700,
            coverage_pct=None,
            had_full_pass=True,
        )
        assert cursor_start == 89_700
        assert mode == "backfill"

    def test_no_full_pass_forces_backfill_safety_net(self):
        """Coverage ≥95% mas full_pass=False → backfill (rede de segurança)."""
        cursor_start, mode = compute_cursor_mode(
            last_start=89_700,
            coverage_pct=98.0,
            had_full_pass=False,
        )
        assert cursor_start == 89_700
        assert mode == "backfill"


class TestDeltaMode:
    def test_exactly_at_threshold(self):
        cursor_start, mode = compute_cursor_mode(
            last_start=89_700,
            coverage_pct=95.0,
            had_full_pass=True,
        )
        assert cursor_start == 89_700 - DEFAULT_LOOKBACK_BUFFER
        assert mode == "delta"

    def test_high_coverage_with_full_pass(self):
        cursor_start, mode = compute_cursor_mode(
            last_start=15_000,
            coverage_pct=98.5,
            had_full_pass=True,
        )
        assert cursor_start == 15_000 - DEFAULT_LOOKBACK_BUFFER
        assert mode == "delta"

    def test_custom_lookback_buffer(self):
        cursor_start, mode = compute_cursor_mode(
            last_start=15_000,
            coverage_pct=98.0,
            had_full_pass=True,
            lookback_buffer=1000,
        )
        assert cursor_start == 14_000
        assert mode == "delta"


class TestFeatureFlag:
    def test_kill_switch_forces_backfill(self):
        """`DELTA_ONLY_ENABLED=0` é rollback rápido — força backfill."""
        cursor_start, mode = compute_cursor_mode(
            last_start=89_700,
            coverage_pct=98.0,
            had_full_pass=True,
            delta_only_enabled=False,
        )
        assert cursor_start == 89_700
        assert mode == "backfill"

    def test_default_enabled(self):
        """Sem passar flag, default é enabled."""
        cursor_start, mode = compute_cursor_mode(
            last_start=89_700,
            coverage_pct=98.0,
            had_full_pass=True,
        )
        assert mode == "delta"


class TestDeltaModeSafety:
    """Documenta a invariante: cursor_start < last_start em delta mode.

    Garantia complementar fica em base_spider._persist_cursor que
    usa max(self._max_start_seen, prev_last_start) — nunca regride
    o high water mark mesmo se delta run termina cedo.
    """

    def test_delta_cursor_strictly_below_last_start(self):
        cursor_start, mode = compute_cursor_mode(
            last_start=89_700,
            coverage_pct=98.0,
            had_full_pass=True,
        )
        assert mode == "delta"
        assert cursor_start < 89_700
        assert cursor_start == 89_700 - DEFAULT_LOOKBACK_BUFFER

    def test_backfill_cursor_equals_last_start(self):
        cursor_start, mode = compute_cursor_mode(
            last_start=62_381,
            coverage_pct=9.5,
            had_full_pass=False,
        )
        assert mode == "backfill"
        assert cursor_start == 62_381

    def test_tcon_inherited_last_start_1_recovers_via_full_rescan(self):
        """Story 5.2: TCON ficou com last_start=1 herdado da versão antiga
        do cursor reset. Em delta mode, cursor_start = max(0, 1 - 500) = 0.

        O spider arranca em Start=0 (após o fix do request emit), faz
        scan completo, persiste max_seen ≈ universe_size. Próxima run
        já entra em delta normal (last_start - LOOKBACK).
        """
        cursor_start, mode = compute_cursor_mode(
            last_start=1,
            coverage_pct=97.9,
            had_full_pass=True,
        )
        assert mode == "delta"
        assert cursor_start == 0  # clamp em zero, garantia de recovery


class TestEdgeCases:
    def test_lookback_does_not_go_negative(self):
        """`last_start - LOOKBACK_BUFFER` clamped a 0."""
        cursor_start, mode = compute_cursor_mode(
            last_start=300,  # < default LOOKBACK_BUFFER (500)
            coverage_pct=99.0,
            had_full_pass=True,
        )
        assert cursor_start == 0
        assert mode == "delta"

    def test_custom_threshold_lower(self):
        """Threshold mais baixo activa delta mais cedo."""
        cursor_start, mode = compute_cursor_mode(
            last_start=12_000,
            coverage_pct=85.0,
            had_full_pass=True,
            threshold_pct=80.0,
        )
        assert mode == "delta"

    def test_zero_universe_returns_none_pct_handled(self):
        """coverage_pct=None (universe=0 ou desconhecido) → backfill."""
        cursor_start, mode = compute_cursor_mode(
            last_start=100,
            coverage_pct=None,
            had_full_pass=True,
        )
        assert mode == "backfill"
