def analyze_market(market_data):

    indicators = market_data.get("市場指標", {})

    result = {
        "市場環境評価": {},
        "総合コメント": [],
        "注意事項": [],
        "取得日時": market_data.get("取得日時"),
    }

    def get_change(name):
        item = indicators.get(name)
        if not item:
            return None
        return item.get("前日比率")

    # 日本株市場
    for name in ("日経平均", "TOPIX連動ETF"):
        change = get_change(name)

        if change is None:
            status = "未評価"
        elif change >= 1:
            status = "上昇"
        elif change <= -1:
            status = "下落"
        else:
            status = "小動き"

        result["市場環境評価"][name] = {
            "前日比率": change,
            "評価": status,
        }

    # 米国株市場
    for name in ("NYダウ", "NASDAQ"):
        change = get_change(name)

        if change is None:
            status = "未評価"
        elif change >= 1:
            status = "上昇"
        elif change <= -1:
            status = "下落"
        else:
            status = "小動き"

        result["市場環境評価"][name] = {
            "前日比率": change,
            "評価": status,
        }

    # 為替
    change = get_change("ドル円")

    result["市場環境評価"]["ドル円"] = {
        "前日比率": change,
        "評価": (
            "円安方向"
            if change is not None and change >= 0.3
            else "円高方向"
            if change is not None and change <= -0.3
            else "小動き"
            if change is not None
            else "未評価"
        ),
    }

    # VIX
    vix = indicators.get("VIX指数", {}).get("終値")

    if vix is None:
        vix_status = "未評価"
    elif vix >= 30:
        vix_status = "警戒水準"
    elif vix >= 20:
        vix_status = "やや警戒"
    else:
        vix_status = "比較的落ち着いた水準"

    result["市場環境評価"]["VIX指数"] = {
        "数値": vix,
        "評価": vix_status,
    }

    # 米国金利
    yield_value = indicators.get(
        "米国10年国債利回り", {}
    ).get("終値")

    result["市場環境評価"]["米国10年国債利回り"] = {
        "数値": yield_value,
        "評価": (
            "数値確認済み"
            if yield_value is not None
            else "未評価"
        ),
    }

    result["注意事項"].append(
        "市場環境の評価は前日比などに基づく参考情報であり、"
        "個別企業の投資判断を直接示すものではありません。"
    )

    result["注意事項"].append(
        "TOPIX連動ETFはTOPIX指数そのものではありません。"
    )
    # 市場環境の表示用コメントを作成
    comments = []

    for name, item in result["市場環境評価"].items():
        change = item.get("前日比率")
        value = item.get("数値")
        status = item.get("評価", "未評価")

        if change is not None:
            comments.append(
                f"{name}：前日比 {change:+.3f}%、評価は{status}"
            )
        elif value is not None:
            unit = "%" if name == "米国10年国債利回り" else "ポイント"
            comments.append(
                f"{name}：{value}{unit}、評価は{status}"
            )
        else:
            comments.append(
                f"{name}：未評価"
            )

    result["市場環境の表示用コメント"] = comments
    return result
