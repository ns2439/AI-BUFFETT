from datetime import date, datetime, timezone

import pandas as pd
import pytest

from market_data.yahoo_finance import (
    MARKET_INSTRUMENTS,
    MarketDataError,
    YahooFinanceProvider,
)


def test_quote_uses_daily_close_and_calculates_change(monkeypatch) -> None:
    dates = pd.date_range("2026-12-03", periods=2, freq="D", tz="UTC")

    class FakeTicker:
        def history(self, **kwargs):
            assert kwargs["period"] == "5d"
            assert kwargs["interval"] == "1d"
            assert kwargs["auto_adjust"] is False
            return pd.DataFrame({"Close": [100.0, 105.0]}, index=dates)

        def get_history_metadata(self):
            return {"currency": "USD"}

    monkeypatch.setattr("market_data.yahoo_finance.yf.Ticker", lambda symbol: FakeTicker())

    quote = YahooFinanceProvider().get_quote("Test", "TEST", "USD")

    assert quote.close == 105.0
    assert quote.change_percent == pytest.approx(5.0)
    assert quote.market_date == date(2026, 12, 4)
    assert quote.currency == "USD"
    assert quote.retrieved_at.tzinfo == timezone.utc
    assert "finance.yahoo.com/quote/TEST" in quote.source_url


def test_history_requires_30_closes(monkeypatch) -> None:
    class FakeTicker:
        def history(self, **kwargs):
            return pd.DataFrame({"Close": [100.0] * 29}, index=pd.date_range("2026-01-01", periods=29))

        def get_history_metadata(self):
            return {"currency": "USD"}

    monkeypatch.setattr("market_data.yahoo_finance.yf.Ticker", lambda symbol: FakeTicker())

    with pytest.raises(MarketDataError, match="30件以上"):
        YahooFinanceProvider().get_price_history("TEST")


def test_price_history_uses_adjusted_closes_and_provider_currency(monkeypatch) -> None:
    dates = pd.date_range("2026-01-01", periods=30, freq="D")

    class FakeTicker:
        def history(self, **kwargs):
            assert kwargs["period"] == "1y"
            assert kwargs["auto_adjust"] is True
            return pd.DataFrame({"Close": [100.0 + index for index in range(30)]}, index=dates)

        def get_history_metadata(self):
            return {"currency": "JPY", "exchangeName": "JPX"}

    monkeypatch.setattr("market_data.yahoo_finance.yf.Ticker", lambda symbol: FakeTicker())

    history = YahooFinanceProvider().get_price_history("7203.T")

    assert history.symbol == "7203.T"
    assert history.currency == "JPY"
    assert history.exchange_name == "JPX"
    assert history.metadata_error is None
    assert len(history.closes) == 30


def test_snapshot_keeps_successes_and_reports_unavailable_symbols(monkeypatch) -> None:
    class FakeProvider(YahooFinanceProvider):
        def get_quote(self, name: str, symbol: str, currency: str):
            if symbol == MARKET_INSTRUMENTS[0][1]:
                raise MarketDataError("unavailable")
            return object()

    snapshot = FakeProvider().get_market_snapshot()

    assert len(snapshot.quotes) == len(MARKET_INSTRUMENTS) - 1
    assert snapshot.errors == ("unavailable",)


def test_invalid_symbol_is_rejected_before_network_call(monkeypatch) -> None:
    def fail_if_called(symbol):
        raise AssertionError("network call should not occur")

    monkeypatch.setattr("market_data.yahoo_finance.yf.Ticker", fail_if_called)

    with pytest.raises(MarketDataError, match="形式"):
        YahooFinanceProvider().get_price_history("INVALID/TICKER")
