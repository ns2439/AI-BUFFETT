import json
import re

import pytest

from ui.tradingview_chart import build_tradingview_embed, to_tradingview_symbol


@pytest.mark.parametrize(
    ("yahoo_symbol", "exchange_name", "expected"),
    [
        ("7203.T", None, "TSE:7203"),
        ("AAPL", "NMS", "NASDAQ:AAPL"),
        ("KO", "NYQ", "NYSE:KO"),
        ("^GSPC", None, "SP:SPX"),
    ],
)
def test_maps_yahoo_symbols_to_tradingview(
    yahoo_symbol: str, exchange_name: str | None, expected: str
) -> None:
    assert to_tradingview_symbol(yahoo_symbol, exchange_name) == expected


def test_embed_uses_daily_dark_chart_for_selected_symbol() -> None:
    embed = build_tradingview_embed("AAPL", "NMS")
    config_match = re.search(
        r'<script[^>]*embed-widget-advanced-chart\.js" async>\s*(\{.*?\})\s*</script>',
        embed,
        re.DOTALL,
    )

    assert config_match is not None
    config = json.loads(config_match.group(1))
    assert config["symbol"] == "NASDAQ:AAPL"
    assert config["interval"] == "D"
    assert config["theme"] == "dark"
    assert config["allow_symbol_change"] is False


def test_rejects_unsafe_symbol_input() -> None:
    with pytest.raises(ValueError, match="銘柄コード"):
        build_tradingview_embed('AAPL</script><script>alert("x")')
