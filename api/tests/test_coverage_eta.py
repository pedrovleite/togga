"""Story 3.2: testes para `compute_eta` + `pick_rate`.

Cobre todos os AC:
- Rate fallback 3d → 7d → 14d → insufficient_data
- Aritmética com casos de borda (current > target → reached)
- Universe pequeno + rate alto → dias pequenos
"""

from datetime import date

from coverage_eta import compute_eta, pick_rate


TODAY = date(2026, 5, 16)


class TestPickRate:
    def test_prefers_3d_when_positive(self):
        assert pick_rate(100.0, 200.0, 300.0) == (100.0, "3d")

    def test_falls_back_to_7d_when_3d_zero(self):
        assert pick_rate(0.0, 200.0, 300.0) == (200.0, "7d")

    def test_falls_back_to_14d_when_3d_and_7d_zero(self):
        assert pick_rate(0.0, 0.0, 300.0) == (300.0, "14d")

    def test_falls_back_to_7d_when_3d_none(self):
        assert pick_rate(None, 150.0, 200.0) == (150.0, "7d")

    def test_insufficient_when_all_none_or_zero(self):
        assert pick_rate(None, None, None) == (None, "insufficient_data")
        assert pick_rate(0.0, 0.0, 0.0) == (None, "insufficient_data")


class TestComputeEta:
    def test_basic_three_milestones(self):
        # universe=100, current=10, rate=10/day → 50% em 4d, 80% em 7d, 100% em 9d.
        milestones = compute_eta(
            current_count=10, total_universe=100,
            rate_3d=10.0, rate_7d=None, rate_14d=None,
            today=TODAY,
        )
        assert [m.pct for m in milestones] == [50, 80, 100]
        assert milestones[0].target_count == 50
        assert milestones[0].days_remaining == 4
        assert milestones[0].rate_used == "3d"
        assert milestones[2].days_remaining == 9
        assert milestones[2].target_count == 100

    def test_milestone_already_reached(self):
        # universe=100, current=60 → 50% reached, 80% em 2d, 100% em 4d.
        milestones = compute_eta(
            current_count=60, total_universe=100,
            rate_3d=10.0, rate_7d=None, rate_14d=None,
            today=TODAY,
        )
        assert milestones[0].reached is True
        assert milestones[0].days_remaining == 0
        assert milestones[0].eta_date == TODAY
        assert milestones[1].reached is False
        assert milestones[1].days_remaining == 2

    def test_all_reached_when_current_above_universe(self):
        milestones = compute_eta(
            current_count=120, total_universe=100,
            rate_3d=10.0, rate_7d=None, rate_14d=None,
            today=TODAY,
        )
        for m in milestones:
            assert m.reached is True
            assert m.days_remaining == 0

    def test_insufficient_data_when_all_rates_zero(self):
        milestones = compute_eta(
            current_count=10, total_universe=100,
            rate_3d=0.0, rate_7d=0.0, rate_14d=0.0,
            today=TODAY,
        )
        for m in milestones:
            assert m.rate_used == "insufficient_data"
            assert m.eta_date is None
            assert m.days_remaining is None
            assert m.reached is False

    def test_ceil_rounds_up_days(self):
        # current=0, universe=100, rate=11/day → 50%: ceil(50/11)=5
        milestones = compute_eta(
            current_count=0, total_universe=100,
            rate_3d=11.0, rate_7d=None, rate_14d=None,
            today=TODAY,
        )
        assert milestones[0].days_remaining == 5  # 50/11 = 4.54 → 5

    def test_real_prod_scenario(self):
        """Cenário aproximado de prod 2026-05-16."""
        # current=101 595, universe=394 268, rate ~3000/day
        milestones = compute_eta(
            current_count=101_595, total_universe=394_268,
            rate_3d=3000.0, rate_7d=4000.0, rate_14d=2500.0,
            today=TODAY,
        )
        # 50% = 197134; missing = 95539; rate=3000 → 32 days
        assert milestones[0].pct == 50
        assert milestones[0].days_remaining == 32
        # 100% = 394268; missing = 292673; rate=3000 → 98 days
        assert milestones[2].days_remaining == 98
        assert all(m.rate_used == "3d" for m in milestones)
