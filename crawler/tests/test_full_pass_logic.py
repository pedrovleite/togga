"""Tests para a lógica de full_pass DB-driven (Story 4.2).

Função pura em `togga_crawler.full_pass_logic` — sem Scrapy nem DB.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from togga_crawler.full_pass_logic import compute_full_pass_decision


class TestUniverseUnknown:
    def test_unknown_universe_never_marks(self):
        new_consec, mark = compute_full_pass_decision(
            new_start=100_000,
            inserts_this_run=0,
            prev_consecutive=5,
            universe_size=None,
            had_full_pass=False,
        )
        assert new_consec == 5  # preservado
        assert mark is False


class TestRunIncomplete:
    def test_below_universe_keeps_consecutive(self):
        new_consec, mark = compute_full_pass_decision(
            new_start=50_000,
            inserts_this_run=0,
            prev_consecutive=1,
            universe_size=89_700,
            had_full_pass=False,
        )
        assert new_consec == 1
        assert mark is False


class TestReachedEndWithInserts:
    def test_resets_consecutive(self):
        new_consec, mark = compute_full_pass_decision(
            new_start=89_800,
            inserts_this_run=12,
            prev_consecutive=1,
            universe_size=89_700,
            had_full_pass=False,
        )
        assert new_consec == 0
        assert mark is False


class TestReachedEndZeroInserts:
    def test_first_zero_increments_no_mark(self):
        new_consec, mark = compute_full_pass_decision(
            new_start=89_800,
            inserts_this_run=0,
            prev_consecutive=0,
            universe_size=89_700,
            had_full_pass=False,
        )
        assert new_consec == 1
        assert mark is False  # precisa de 2 consecutivos

    def test_second_zero_marks_full_pass(self):
        new_consec, mark = compute_full_pass_decision(
            new_start=89_800,
            inserts_this_run=0,
            prev_consecutive=1,
            universe_size=89_700,
            had_full_pass=False,
        )
        assert new_consec == 2
        assert mark is True

    def test_already_marked_re_marks_to_refresh_timestamp(self):
        """Mesmo já tendo full_pass, novo pass com 2+ consecutive=0 refresca.

        A coluna `last_completed_full_pass_at` representa a ÚLTIMA
        full pass, não a primeira — utility para monitoring.
        """
        new_consec, mark = compute_full_pass_decision(
            new_start=89_800,
            inserts_this_run=0,
            prev_consecutive=2,
            universe_size=89_700,
            had_full_pass=True,
        )
        assert new_consec == 3
        assert mark is True


class TestAbortedRunsDoNotCount:
    def test_aborted_zero_does_not_increment(self):
        new_consec, mark = compute_full_pass_decision(
            new_start=50_000,  # below universe
            inserts_this_run=0,
            prev_consecutive=1,
            universe_size=89_700,
            had_full_pass=False,
        )
        assert new_consec == 1
        assert mark is False

    def test_aborted_with_inserts_does_not_reset(self):
        new_consec, mark = compute_full_pass_decision(
            new_start=50_000,
            inserts_this_run=10,
            prev_consecutive=1,
            universe_size=89_700,
            had_full_pass=False,
        )
        assert new_consec == 1
        assert mark is False


class TestReachedEndHint:
    def test_hint_overrides_below_universe(self):
        """Spider sinaliza natural-end mesmo com last_start < universe."""
        new_consec, mark = compute_full_pass_decision(
            new_start=50_000,
            inserts_this_run=0,
            prev_consecutive=1,
            universe_size=89_700,
            had_full_pass=False,
            reached_end_hint=True,
        )
        assert new_consec == 2  # incrementa porque hint=True
        assert mark is True

    def test_hint_unknown_universe(self):
        """Hint funciona mesmo com universe desconhecido."""
        new_consec, mark = compute_full_pass_decision(
            new_start=50_000,
            inserts_this_run=0,
            prev_consecutive=1,
            universe_size=None,
            had_full_pass=False,
            reached_end_hint=True,
        )
        assert new_consec == 2
        assert mark is True

    def test_no_hint_still_uses_db_heuristic(self):
        """Sem hint, lógica DB-driven mantém comportamento."""
        new_consec, mark = compute_full_pass_decision(
            new_start=89_800,
            inserts_this_run=0,
            prev_consecutive=1,
            universe_size=89_700,
            had_full_pass=False,
            reached_end_hint=False,
        )
        assert new_consec == 2
        assert mark is True


class TestEdgeCases:
    def test_exact_boundary_counts_as_reached_end(self):
        new_consec, mark = compute_full_pass_decision(
            new_start=89_700,
            inserts_this_run=0,
            prev_consecutive=1,
            universe_size=89_700,
            had_full_pass=False,
        )
        assert new_consec == 2
        assert mark is True

    def test_after_full_pass_universe_grew_resets(self):
        """Já houve full_pass; novo run encontra inserts → reseta."""
        new_consec, mark = compute_full_pass_decision(
            new_start=95_000,
            inserts_this_run=50,
            prev_consecutive=5,
            universe_size=89_700,
            had_full_pass=True,
        )
        assert new_consec == 0
        assert mark is False  # já estava marcado
