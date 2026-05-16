"""Story 4.3: testes para `rescan_watchdog_logic`."""

from togga_crawler.rescan_watchdog_logic import (
    RunStats,
    compute_consecutive_useless,
    pct_util,
    should_flag,
)


def r(n, c, total):
    """Helper: scraped derived from total."""
    return RunStats(inserts_new=n, updates_changed=c, scraped=total)


class TestPctUtil:
    def test_basic(self):
        assert pct_util(RunStats(10, 5, 100)) == 0.15

    def test_zero_scraped_returns_none(self):
        assert pct_util(RunStats(0, 0, 0)) is None


class TestConsecutiveUseless:
    def test_three_useless_in_a_row(self):
        runs = [r(2, 1, 100), r(1, 2, 100), r(0, 5, 100)]  # 3, 3, 5 %
        assert compute_consecutive_useless(runs) == 3

    def test_stops_at_useful_run(self):
        # Mais recente -> mais antiga. Last two são useless mas o 3º (oldest) é útil.
        runs = [r(2, 1, 100), r(0, 5, 100), r(20, 30, 100)]
        assert compute_consecutive_useless(runs) == 2

    def test_only_first_useful_resets(self):
        runs = [r(50, 0, 100), r(0, 0, 100), r(0, 0, 100)]
        assert compute_consecutive_useless(runs) == 0

    def test_empty_returns_zero(self):
        assert compute_consecutive_useless([]) == 0

    def test_run_with_no_scraped_breaks_sequence(self):
        """Run com scraped=0 quebra sequência (conservador)."""
        runs = [r(0, 0, 100), r(0, 0, 0), r(0, 0, 100)]
        assert compute_consecutive_useless(runs) == 1

    def test_custom_threshold(self):
        # Threshold 30%: runs com 25% e 28% contam como useless.
        runs = [r(25, 0, 100), r(28, 0, 100), r(50, 0, 100)]
        assert compute_consecutive_useless(runs, threshold=0.30) == 2


class TestShouldFlag:
    def test_flag_when_three_consecutive(self):
        runs = [r(2, 1, 100), r(1, 2, 100), r(0, 5, 100)]
        flag, consec = should_flag(runs)
        assert flag is True
        assert consec == 3

    def test_no_flag_when_only_two(self):
        runs = [r(2, 1, 100), r(0, 5, 100), r(30, 30, 100)]
        flag, consec = should_flag(runs)
        assert flag is False
        assert consec == 2

    def test_custom_consecutive_threshold(self):
        runs = [r(2, 1, 100), r(0, 5, 100)]
        flag, _ = should_flag(runs, consecutive_needed=2)
        assert flag is True
