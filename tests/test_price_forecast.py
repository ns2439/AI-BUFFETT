from datetime import date

import pytest

from analysis.price_forecast import (
    ForecastInputError,
    forecast_price_scenarios,
)


def test_price_scenarios_are_ordered_and_bounded_by_horizon() -> None:
    closes = [100 + (index % 7) * 1.5 + index * 0.4 for index in range(40)]

    forecast = forecast_price_scenarios(
        closes,
        horizon_trading_days=63,
        as_of_date=date(2026, 12, 4),
        data_source="test fixture",
        today=date(2026, 12, 6),
    )

    assert forecast.observation_count == 40
    assert forecast.p10 < forecast.p50 < forecast.p90
    assert forecast.last_close == closes[-1]


def test_flat_prices_produce_identical_scenarios() -> None:
    closes = [125.0] * 30

    forecast = forecast_price_scenarios(
        closes,
        horizon_trading_days=21,
        as_of_date=date(2026, 12, 4),
        data_source="test fixture",
        today=date(2026, 12, 6),
    )

    assert forecast.p10 == pytest.approx(125.0)
    assert forecast.p50 == pytest.approx(125.0)
    assert forecast.p90 == pytest.approx(125.0)


def test_rejects_insufficient_and_stale_price_history() -> None:
    with pytest.raises(ForecastInputError, match="最低30件"):
        forecast_price_scenarios(
            [100.0] * 29,
            horizon_trading_days=21,
            as_of_date=date(2026, 12, 4),
            data_source="test fixture",
            today=date(2026, 12, 6),
        )

    with pytest.raises(ForecastInputError, match="古いため"):
        forecast_price_scenarios(
            [100.0] * 30,
            horizon_trading_days=21,
            as_of_date=date(2026, 11, 1),
            data_source="test fixture",
            today=date(2026, 12, 6),
        )


def test_rejects_invalid_values_and_future_dates() -> None:
    with pytest.raises(ForecastInputError, match="数値"):
        forecast_price_scenarios(
            [100.0] * 29 + ["unknown"],
            horizon_trading_days=21,
            as_of_date=date(2026, 12, 4),
            data_source="test fixture",
            today=date(2026, 12, 6),
        )

    with pytest.raises(ForecastInputError, match="未来"):
        forecast_price_scenarios(
            [100.0] * 30,
            horizon_trading_days=21,
            as_of_date=date(2026, 12, 7),
            data_source="test fixture",
            today=date(2026, 12, 6),
        )


def test_rejects_unreasonable_horizon_and_nonpositive_close() -> None:
    with pytest.raises(ForecastInputError, match="1〜252"):
        forecast_price_scenarios(
            [100.0] * 30,
            horizon_trading_days=253,
            as_of_date=date(2026, 12, 4),
            data_source="test fixture",
            today=date(2026, 12, 6),
        )

    with pytest.raises(ForecastInputError, match="0より大きい"):
        forecast_price_scenarios(
            [100.0] * 29 + [0.0],
            horizon_trading_days=21,
            as_of_date=date(2026, 12, 4),
            data_source="test fixture",
            today=date(2026, 12, 6),
        )


def test_requires_a_data_source() -> None:
    with pytest.raises(ForecastInputError, match="出典"):
        forecast_price_scenarios(
            [100.0] * 30,
            horizon_trading_days=21,
            as_of_date=date(2026, 12, 4),
            data_source=" ",
            today=date(2026, 12, 6),
        )
