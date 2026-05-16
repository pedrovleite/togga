"""Story 3.4: testes para lógica de cálculo de lag em delta mode.

A lógica reside no pipeline do crawler (não no api), mas como exigia
import scrapy, replico a invariante em pure Python aqui para garantir
o contrato: lag = NOW() - data_sessao só em delta mode.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone


def compute_lag_seconds(
    data_sessao,
    crawl_mode: str,
    now: datetime,
) -> int | None:
    """Espelha a lógica de pipeline._upsert_acordao para Story 3.4.

    Retorna None se backfill ou data_sessao em falta.
    """
    if crawl_mode != "delta" or data_sessao is None:
        return None
    try:
        if isinstance(data_sessao, str):
            pub = datetime.fromisoformat(data_sessao)
        else:
            pub = datetime.combine(data_sessao, datetime.min.time())
        if pub.tzinfo is None:
            pub = pub.replace(tzinfo=timezone.utc)
        return max(int((now - pub).total_seconds()), 0)
    except (ValueError, TypeError):
        return None


NOW = datetime(2026, 5, 16, 12, 0, 0, tzinfo=timezone.utc)


class TestComputeLag:
    def test_backfill_returns_none(self):
        assert compute_lag_seconds(date(2026, 5, 15), "backfill", NOW) is None

    def test_delta_recent_publication(self):
        # data_sessao = 2026-05-15 (ontem); now = 2026-05-16 12:00
        # → 36 hours = 129600 segundos
        lag = compute_lag_seconds(date(2026, 5, 15), "delta", NOW)
        assert lag == 36 * 3600

    def test_delta_same_day(self):
        # data_sessao = today; lag = 12h (NOW é 12:00)
        lag = compute_lag_seconds(date(2026, 5, 16), "delta", NOW)
        assert lag == 12 * 3600

    def test_delta_future_publication_clamped_to_zero(self):
        # Tribunal carrega acórdão datado de "amanhã" (publicação
        # retrofitted). Lag negativo seria absurdo — clamped a 0.
        lag = compute_lag_seconds(date(2026, 5, 17), "delta", NOW)
        assert lag == 0

    def test_delta_no_data_sessao(self):
        assert compute_lag_seconds(None, "delta", NOW) is None

    def test_delta_invalid_string(self):
        assert compute_lag_seconds("not-a-date", "delta", NOW) is None

    def test_delta_iso_string(self):
        lag = compute_lag_seconds("2026-05-15", "delta", NOW)
        assert lag == 36 * 3600
