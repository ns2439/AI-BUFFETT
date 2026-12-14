import json
import urllib.request
from datetime import datetime, timezone, timedelta

JST = timezone(timedelta(hours=9))

MARKET_SYMBOLS = {
    "日経平均": "^N225",
    "TOPIX連動ETF": "1306.T",
    "NYダウ": "^DJI",
    "NASDAQ": "^IXIC",
    "ドル円": "JPY=X",
    "米国10年国債利回り": "^TNX",
    "VIX指数": "^VIX",
}


def get_market_data():
    results = {
        "取得日時": datetime.now(JST).isoformat(timespec="seconds"),
        "市場指標": {},
        "取得エラー": [],
    }

    for name, symbol in MARKET_SYMBOLS.items():
        try:
            url = (
                "https://query1.finance.yahoo.com/v8/finance/chart/"
                + symbol
                + "?range=5d&interval=1d"
            )

            request = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
            )

            with urllib.request.urlopen(request, timeout=15) as response:
                data = json.loads(response.read().decode("utf-8"))

            result = data["chart"]["result"][0]
            quote = result["indicators"]["quote"][0]
            closes = quote["close"]
            timestamps = result["timestamp"]

            valid = [
                (timestamps[i], closes[i])
                for i in range(len(closes))
                if closes[i] is not None
            ]

            if not valid:
                raise ValueError("有効な終値がありません")

            latest_time, latest_close = valid[-1]
            previous_close = valid[-2][1] if len(valid) >= 2 else None

            change_percent = None
            if previous_close not in (None, 0):
                change_percent = round(
                    (latest_close - previous_close)
                    / previous_close * 100,
                    3,
                )

            results["市場指標"][name] = {
                "銘柄コード": symbol,
                "終値": round(latest_close, 4),
                "前日比率": change_percent,
                "データ日付": datetime.fromtimestamp(
                    latest_time, JST
                ).strftime("%Y-%m-%d"),
            }

        except Exception as error:
            results["取得エラー"].append({
                "指標": name,
                "銘柄コード": symbol,
                "理由": str(error),
            })

    return results


if __name__ == "__main__":
    print(json.dumps(
        get_market_data(),
        ensure_ascii=False,
        indent=2,
    ))
