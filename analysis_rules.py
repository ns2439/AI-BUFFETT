
def build_analysis(financial_data):
    """
    Python側で金融指標の意味・評価可能性を整理する。
    根拠のない割安・割高判定や企業評価を防止する。
    """

    result = {
        "企業名": financial_data.get("企業名", "不明"),
        "金融指標": financial_data,
        "評価材料": {},
        "評価状態": {},
        "注意事項": [],
        "追加確認事項": []
    }

    definitions = {
        "PER": "株価が1株当たり利益の何倍かを示す指標",
        "PBR": "株価が1株当たり純資産の何倍かを示す指標",
        "ROE": "自己資本に対する純利益の割合",
        "営業利益率": "売上高に対する営業利益の割合"
    }

    for key, definition in definitions.items():
        value = financial_data.get(key)

        if value is None:
            result["評価状態"][key] = "未評価"
            result["注意事項"].append(
                f"{key}はデータ不足のため評価できません。"
            )
            continue

        if not isinstance(value, (int, float)):
            result["評価状態"][key] = "未評価"
            result["注意事項"].append(
                f"{key}の数値形式が不正です。"
            )
            continue

        if key in ("PER", "PBR") and value <= 0:
            result["評価状態"][key] = "要確認"
            result["注意事項"].append(
                f"{key}が0以下のため通常の評価は適しません。"
            )
            continue

        result["評価状態"][key] = "数値確認済み"
        result["評価材料"][key] = {
            "数値": value,
            "意味": definition,
            "比較評価": "比較データ不足のため未評価"
        }

    # 財務健全性
    financial_health_fields = [
        "自己資本比率",
        "有利子負債",
        "営業キャッシュフロー"
    ]

    missing_health = [
        field for field in financial_health_fields
        if financial_data.get(field) is None
    ]

    result["評価状態"]["財務健全性"] = (
        "未評価" if missing_health else "追加分析可能"
    )

    # 成長性
    growth_fields = [
        "売上高推移",
        "営業利益推移",
        "純利益推移"
    ]

    missing_growth = [
        field for field in growth_fields
        if financial_data.get(field) is None
    ]

    result["評価状態"]["成長性"] = (
        "未評価" if missing_growth else "追加分析可能"
    )

    # 競争優位性
    competitive_fields = [
        "技術力",
        "ブランド",
        "市場シェア",
        "参入障壁"
    ]

    missing_competitive = [
        field for field in competitive_fields
        if financial_data.get(field) is None
    ]

    result["評価状態"]["競争優位性"] = (
        "未評価" if missing_competitive else "追加分析可能"
    )

    # 市場環境
    result["評価状態"]["市場環境"] = "未評価"

    # 投資判断上の注意
    result["注意事項"].extend([
        "同業他社との比較データがないため割安・割高は判定できません。",
        "ROEと営業利益率だけで企業の財務健全性は判定できません。",
        "数値が確認できたことと、企業が優良であることは別です。",
        "入力されていない情報を推測して補完してはいけません。"
    ])

    result["追加確認事項"] = [
        "売上高・営業利益・純利益の過去3〜5年の推移",
        "同業他社のPER・PBR・ROE",
        "自己資本比率と有利子負債",
        "営業キャッシュフロー",
        "技術力・ブランド・市場シェア・参入障壁",
        "業界動向と今後の業績予想"
    ]

    return result
