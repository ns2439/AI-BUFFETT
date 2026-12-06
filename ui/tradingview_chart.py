import json
import re

import streamlit.components.v1 as components


_YAHOO_SYMBOL_PATTERN = re.compile(r"[A-Z0-9.^=-]{1,20}\Z")
_TRADINGVIEW_SYMBOLS = {
    "^GSPC": "SP:SPX",
    "^IXIC": "NASDAQ:IXIC",
    "^N225": "TVC:NI225",
    "JPY=X": "FX_IDC:USDJPY",
}
_TRADINGVIEW_EXCHANGES = {
    "NCM": "NASDAQ",
    "NGM": "NASDAQ",
    "NMS": "NASDAQ",
    "NYQ": "NYSE",
    "NYS": "NYSE",
    "PCX": "NYSEARCA",
    "JPX": "TSE",
}


def to_tradingview_symbol(yahoo_symbol: str, exchange_name: str | None = None) -> str:
    symbol = yahoo_symbol.strip().upper()
    if not _YAHOO_SYMBOL_PATTERN.fullmatch(symbol):
        raise ValueError("銘柄コードの形式を確認してください。")
    if symbol.endswith(".T"):
        return f"TSE:{symbol[:-2]}"
    if symbol in _TRADINGVIEW_SYMBOLS:
        return _TRADINGVIEW_SYMBOLS[symbol]
    exchange = _TRADINGVIEW_EXCHANGES.get((exchange_name or "").upper())
    if exchange:
        return f"{exchange}:{symbol.replace('-', '.')}"
    return symbol


def build_tradingview_embed(symbol: str, exchange_name: str | None = None) -> str:
    config = {
        "autosize": True,
        "symbol": to_tradingview_symbol(symbol, exchange_name),
        "interval": "D",
        "timezone": "Asia/Tokyo",
        "theme": "dark",
        "style": "1",
        "locale": "ja",
        "allow_symbol_change": False,
        "support_host": "https://www.tradingview.com",
    }
    config_json = json.dumps(config, ensure_ascii=True).replace("<", "\\u003c")
    return f"""
<style>
  html, body {{ margin: 0; width: 100%; height: 100%; overflow: hidden; background: #07110f; }}
  .tradingview-widget-container {{ width: 100%; height: 100%; }}
  .tradingview-widget-container__widget {{ width: 100%; height: calc(100% - 22px); }}
  .tradingview-widget-copyright {{ height: 22px; font: 10px sans-serif; text-align: right; }}
  .tradingview-widget-copyright a {{ color: #91e6ce; }}
</style>
<div class="tradingview-widget-container">
  <div class="tradingview-widget-container__widget"></div>
  <div class="tradingview-widget-copyright">
    <a href="https://www.tradingview.com/" rel="noopener nofollow" target="_blank">TradingViewでチャートを見る</a>
  </div>
  <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>
    {config_json}
  </script>
</div>
"""


def render_tradingview_chart(
    symbol: str,
    exchange_name: str | None = None,
    *,
    height: int = 480,
) -> None:
    components.html(
        build_tradingview_embed(symbol, exchange_name),
        height=height,
        scrolling=False,
    )
