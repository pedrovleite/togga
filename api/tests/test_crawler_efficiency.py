"""Story 3.1: testes para `compute_efficiency_metrics`.

Cobre os AC:
- agregação correcta (soma útil / soma scraped, ponderada por dia)
- divisão por zero não rebenta (todos os dias scraped=0 → None)
- dias em falta → sparkline tem None nessa posição
- ordem da sparkline: oldest first
"""

from datetime import date

from crawler_efficiency import compute_efficiency_metrics


TODAY = date(2026, 5, 15)


class TestSparkline:
    def test_empty_map_gives_14_nones(self):
        sparkline, pct = compute_efficiency_metrics({}, TODAY)
        assert sparkline == [None] * 14
        assert pct is None

    def test_oldest_first(self):
        # Hoje: 2026-05-15. Sparkline cobre 2026-05-02..2026-05-15.
        days = {
            date(2026, 5, 2): {"pct_util": 0.1, "scraped": 100,
                                "inserts_new": 10, "updates_changed": 0},
            date(2026, 5, 15): {"pct_util": 0.9, "scraped": 100,
                                 "inserts_new": 90, "updates_changed": 0},
        }
        sparkline, _ = compute_efficiency_metrics(days, TODAY)
        assert len(sparkline) == 14
        assert sparkline[0] == 0.1   # oldest (2026-05-02)
        assert sparkline[-1] == 0.9  # most recent (2026-05-15)
        assert all(v is None for v in sparkline[1:-1])

    def test_window_size_configurable(self):
        sparkline, _ = compute_efficiency_metrics({}, TODAY, window_days=7)
        assert len(sparkline) == 7


class TestWeightedAverage:
    def test_simple_two_day_average(self):
        # Dia 1: scraped=100, útil=80 (80%)
        # Dia 2: scraped=200, útil=20 (10%)
        # Mean dos pct seria 45% — mas weighted = (80+20)/(100+200) = 33%.
        days = {
            date(2026, 5, 14): {"pct_util": 0.8, "scraped": 100,
                                 "inserts_new": 80, "updates_changed": 0},
            date(2026, 5, 15): {"pct_util": 0.1, "scraped": 200,
                                 "inserts_new": 20, "updates_changed": 0},
        }
        _, pct = compute_efficiency_metrics(days, TODAY)
        assert pct is not None
        assert abs(pct - (100 / 300)) < 1e-9

    def test_uses_only_last_7_days(self):
        # Dia há 8 dias deve ser ignorado.
        days = {
            date(2026, 5, 7): {"pct_util": 0.99, "scraped": 10_000,
                                "inserts_new": 9900, "updates_changed": 0},
            date(2026, 5, 15): {"pct_util": 0.5, "scraped": 100,
                                 "inserts_new": 50, "updates_changed": 0},
        }
        _, pct = compute_efficiency_metrics(days, TODAY)
        # Só o dia 15 conta no 7d window.
        assert pct == 0.5

    def test_zero_scraped_does_not_crash(self):
        days = {
            date(2026, 5, 15): {"pct_util": None, "scraped": 0,
                                 "inserts_new": 0, "updates_changed": 0},
        }
        _, pct = compute_efficiency_metrics(days, TODAY)
        assert pct is None

    def test_inserts_plus_updates_changed_counted(self):
        # Útil = inserts_new + updates_changed.
        days = {
            date(2026, 5, 15): {"pct_util": 0.6, "scraped": 100,
                                 "inserts_new": 30, "updates_changed": 30},
        }
        _, pct = compute_efficiency_metrics(days, TODAY)
        assert pct == 0.6

    def test_handles_none_in_row_fields(self):
        """Defensivo: rows com inserts_new=None não rebentam."""
        days = {
            date(2026, 5, 15): {"pct_util": 0.5, "scraped": 100,
                                 "inserts_new": None, "updates_changed": 50},
        }
        _, pct = compute_efficiency_metrics(days, TODAY)
        assert pct == 0.5

    def test_configurable_avg_window(self):
        days = {
            date(2026, 5, 13): {"pct_util": 0.1, "scraped": 100,
                                 "inserts_new": 10, "updates_changed": 0},
            date(2026, 5, 15): {"pct_util": 0.9, "scraped": 100,
                                 "inserts_new": 90, "updates_changed": 0},
        }
        _, pct = compute_efficiency_metrics(days, TODAY, avg_window=3)
        # Window 3d cobre 13, 14, 15. Útil = 10+90 = 100, scraped = 200.
        assert pct == 0.5


class TestEdgeCases:
    def test_sparkline_skips_pct_util_none(self):
        """Se pct_util é None (caso `scraped=0`), sparkline tem None."""
        days = {
            date(2026, 5, 15): {"pct_util": None, "scraped": 0,
                                 "inserts_new": 0, "updates_changed": 0},
        }
        sparkline, _ = compute_efficiency_metrics(days, TODAY)
        assert sparkline[-1] is None

    def test_row_missing_inserts_field(self):
        """Robusto a dicts incompletos (ex.: mocks só com pct_util)."""
        days = {
            date(2026, 5, 15): {"pct_util": 0.5, "scraped": 100},
        }
        sparkline, pct = compute_efficiency_metrics(days, TODAY)
        assert sparkline[-1] == 0.5
        # Sem inserts_new/updates_changed, útil cai a 0 → pct = 0/100 = 0
        assert pct == 0.0
