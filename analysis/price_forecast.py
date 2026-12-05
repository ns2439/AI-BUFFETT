import math
import re
import statistics
import sys
from dataclasses import dataclass
from datetime import date
from typing import Sequence


MIN_CLOSES = 30
MAX_HORIZON_TRADING_DAYS = 252
MAX_PRICE_AGE_DAYS = 14
SCENARIO_Z_SCORE = 1.2815515655446004


class ForecastInputError(ValueError):
    """Raised when supplied price history cannot support a scenario estimate."""


@dataclass(frozen=True)
class PriceForecast:
    as_of_date: date
    data_source: str
    observation_count: int
    horizon_trading_days: int
    last_close: float
    p10: float
    p50: float
    p90: float
    mean_daily_log_return: float
    daily_log_return_volatility: float


def parse_closing_prices(raw_prices: str) -> tuple[float, ...]:
    lines = raw_prices.splitlines()
    prices: list[float] = []

    for line_number, line in enumerate(lines, start=1):
        value = line.strip()
        if not value:
            continue
        if re.search(r"[,;]", value):
            raise ForecastInputError(
                f"{line_number}行目: 価格は1行に1つずつ入力してください（桁区切りカンマは不可）。"
            )
        try:
            price = float(value)
        except ValueError as exc:
            raise ForecastInputError(f"{line_number}行目: 終値を数値として読み取れません。") from exc
        if not math.isfinite(price) or price <= 0:
            raise ForecastInputError(f"{line_number}行目: 終値は0より大きい有限の数値にしてください。")
        prices.append(price)

    if len(prices) < MIN_CLOSES:
        raise ForecastInputError(
            f"有効な終値が{len(prices)}件です。最低{MIN_CLOSES}件（29日分以上の変化）が必要です。"
        )
    return tuple(prices)


def forecast_price_scenarios(
    closing_prices: Sequence[float],
    horizon_trading_days: int,
    as_of_date: date,
    data_source: str,
    today: date | None = None,
) -> PriceForecast:
    current_date = today or date.today()
    source = data_source.strip()
    if not source:
        raise ForecastInputError("価格データの出典を入力してください。")
    if len(source) > 160:
        raise ForecastInputError("価格データの出典は160文字以内で入力してください。")
    if as_of_date > current_date:
        raise ForecastInputError("最終終値の日付が未来です。日付を確認してください。")
    if (current_date - as_of_date).days > MAX_PRICE_AGE_DAYS:
        raise ForecastInputError(
            f"最終終値が{MAX_PRICE_AGE_DAYS}日より古いため、試算を保留します。新しいデータを入力してください。"
        )
    if (
        isinstance(horizon_trading_days, bool)
        or not isinstance(horizon_trading_days, int)
        or not 1 <= horizon_trading_days <= MAX_HORIZON_TRADING_DAYS
    ):
        raise ForecastInputError(
            f"予測期間は1〜{MAX_HORIZON_TRADING_DAYS}営業日の整数で指定してください。"
        )
    if len(closing_prices) < MIN_CLOSES:
        raise ForecastInputError(
            f"終値は古い順に最低{MIN_CLOSES}件必要です。現在は{len(closing_prices)}件です。"
        )

    validated_prices: list[float] = []
    for index, price in enumerate(closing_prices, start=1):
        if isinstance(price, bool) or not isinstance(price, (int, float)):
            raise ForecastInputError(f"{index}件目の終値が数値ではありません。")
        numeric_price = float(price)
        if not math.isfinite(numeric_price) or numeric_price <= 0:
            raise ForecastInputError(f"{index}件目の終値は0より大きい有限の数値にしてください。")
        validated_prices.append(numeric_price)

    log_prices = [math.log(price) for price in validated_prices]
    log_returns = [
        current - previous for previous, current in zip(log_prices, log_prices[1:])
    ]
    mean_daily_log_return = statistics.fmean(log_returns)
    daily_log_return_volatility = statistics.stdev(log_returns)

    center_log_price = log_prices[-1] + mean_daily_log_return * horizon_trading_days
    range_log_price = (
        SCENARIO_Z_SCORE
        * daily_log_return_volatility
        * math.sqrt(horizon_trading_days)
    )
    p10 = _safe_exp(center_log_price - range_log_price)
    p50 = _safe_exp(center_log_price)
    p90 = _safe_exp(center_log_price + range_log_price)

    return PriceForecast(
        as_of_date=as_of_date,
        data_source=source,
        observation_count=len(validated_prices),
        horizon_trading_days=horizon_trading_days,
        last_close=validated_prices[-1],
        p10=p10,
        p50=p50,
        p90=p90,
        mean_daily_log_return=mean_daily_log_return,
        daily_log_return_volatility=daily_log_return_volatility,
    )


def _safe_exp(log_price: float) -> float:
    if log_price > math.log(sys.float_info.max):
        raise ForecastInputError("入力値から計算したシナリオが数値範囲を超えます。価格履歴を確認してください。")
    price = math.exp(log_price)
    if not math.isfinite(price) or price <= 0:
        raise ForecastInputError("入力値から有効なシナリオ価格を算出できません。価格履歴を確認してください。")
    return price
