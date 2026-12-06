from collections.abc import Mapping
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
import math
from urllib.parse import quote

import pandas as pd
import yfinance as yf
from curl_cffi.requests.exceptions import RequestException
from yfinance.exceptions import YFException


MARKET_INSTRUMENTS = (
    ("Nikkei 225", "^N225", "JPY"),
    ("TOPIX連動ETF", "1306.T", "JPY"),
    ("S&P 500", "^GSPC", "USD"),
    ("NASDAQ Composite", "^IXIC", "USD"),
    ("USD/JPY", "JPY=X", "JPY"),
)


class MarketDataError(RuntimeError):
    """Raised when Yahoo Finance cannot provide valid price data."""


@dataclass(frozen=True)
class MarketQuote:
    name: str
    symbol: str
    currency: str
    close: float
    change_percent: float | None
    market_date: date
    retrieved_at: datetime
    source_url: str


@dataclass(frozen=True)
class PriceHistory:
    symbol: str
    closes: tuple[float, ...]
    market_date: date
    retrieved_at: datetime
    currency: str | None
    exchange_name: str | None
    metadata_error: str | None
    source: str


@dataclass(frozen=True)
class MarketSnapshot:
    quotes: tuple[MarketQuote, ...]
    errors: tuple[str, ...]
    retrieved_at: datetime


class YahooFinanceProvider:
    """Fetch daily closing prices from Yahoo Finance through yfinance."""

    def get_market_snapshot(self) -> MarketSnapshot:
        quotes: list[MarketQuote] = []
        errors: list[str] = []

        for name, symbol, currency in MARKET_INSTRUMENTS:
            try:
                quotes.append(self.get_quote(name, symbol, currency))
            except MarketDataError as exc:
                errors.append(str(exc))

        return MarketSnapshot(
            quotes=tuple(quotes),
            errors=tuple(errors),
            retrieved_at=datetime.now(timezone.utc),
        )

    def get_quote(self, name: str, symbol: str, currency: str) -> MarketQuote:
        history, _ = self._history(symbol, period="5d", auto_adjust=False)
        closes = history["Close"].dropna()
        if closes.empty:
            raise MarketDataError(f"{name} ({symbol}): Yahoo Financeから終値を取得できませんでした。")

        close = float(closes.iloc[-1])
        if not math.isfinite(close) or close <= 0:
            raise MarketDataError(f"{name} ({symbol}): 有効な終値ではありません。")
        change_percent = None
        if len(closes) >= 2:
            previous_close = float(closes.iloc[-2])
            if previous_close > 0:
                change_percent = (close / previous_close - 1) * 100

        return MarketQuote(
            name=name,
            symbol=symbol,
            currency=currency,
            close=close,
            change_percent=change_percent,
            market_date=closes.index[-1].date(),
            retrieved_at=datetime.now(timezone.utc),
            source_url=f"https://finance.yahoo.com/quote/{quote(symbol, safe='')}/",
        )

    def get_price_history(self, symbol: str, period: str = "1y") -> PriceHistory:
        history, ticker = self._history(symbol, period=period, auto_adjust=True)
        closes = history["Close"].dropna()
        if len(closes) < 30:
            raise MarketDataError(
                f"{symbol}: 価格シナリオには30件以上の日次終値が必要です。"
            )

        prices = tuple(float(value) for value in closes)
        if any(not math.isfinite(price) or price <= 0 for price in prices):
            raise MarketDataError(f"{symbol}: 有効でない価格データが含まれています。")
        metadata_error = None
        try:
            metadata = ticker.get_history_metadata()
        except (YFException, RequestException, TimeoutError, ConnectionError) as exc:
            metadata = {}
            metadata_error = (
                f"Yahoo Financeの通貨情報を取得できませんでした ({type(exc).__name__})。"
            )
        currency = metadata.get("currency") if isinstance(metadata, Mapping) else None
        exchange_name = metadata.get("exchangeName") if isinstance(metadata, Mapping) else None
        if not isinstance(exchange_name, str):
            exchange_name = None
        if not currency and not metadata_error:
            metadata_error = "Yahoo Financeから通貨情報を取得できませんでした。"

        return PriceHistory(
            symbol=symbol.strip().upper(),
            closes=prices,
            market_date=closes.index[-1].date(),
            retrieved_at=datetime.now(timezone.utc),
            currency=currency,
            exchange_name=exchange_name,
            metadata_error=metadata_error,
            source="Yahoo Finance（調整後日次終値）",
        )

    @staticmethod
    def _history(
        symbol: str, period: str, auto_adjust: bool
    ) -> tuple[pd.DataFrame, yf.Ticker]:
        symbol = symbol.strip()
        if not re.fullmatch(r"[A-Za-z0-9.^=-]{1,20}", symbol):
            raise MarketDataError("銘柄コードの形式を確認してください。")

        ticker = yf.Ticker(symbol)
        try:
            history = ticker.history(
                period=period,
                interval="1d",
                auto_adjust=auto_adjust,
                actions=False,
                timeout=15,
            )
        except (YFException, RequestException, TimeoutError, ConnectionError) as exc:
            raise MarketDataError(
                f"Yahoo Financeから{symbol}を取得できませんでした "
                f"({type(exc).__name__})。しばらくしてから再試行してください。"
            ) from exc

        if history is None or history.empty or "Close" not in history:
            raise MarketDataError(
                f"{symbol}: Yahoo Financeに利用可能な日次終値がありません。"
            )
        return history, ticker
