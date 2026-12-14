import re


CRITICAL_ERROR = "重大エラー"
MINOR_WARNING = "軽微な警告"


def _validation_result(issues, critical_errors, minor_warnings):
    issues = list(dict.fromkeys(issues))
    critical_errors = list(dict.fromkeys(critical_errors))
    minor_warnings = list(dict.fromkeys(minor_warnings))

    return {
        "警告": len(issues) > 0,
        "警告件数": len(issues),
        "警告内容": issues,
        "重大エラー": len(critical_errors) > 0,
        "重大エラー件数": len(critical_errors),
        "重大エラー内容": critical_errors,
        "軽微な警告": len(minor_warnings) > 0,
        "軽微な警告件数": len(minor_warnings),
        "軽微な警告内容": minor_warnings,
    }


def validate_answer(answer, financial_data):
    """
    Dr. Knowの回答を検査する。
    回答の自動修正は行わず、問題の可能性を警告する。
    """

    issues = []
    critical_errors = []
    minor_warnings = []

    def add_issue(message, severity):
        issues.append(message)
        if severity == CRITICAL_ERROR:
            critical_errors.append(message)
        elif severity == MINOR_WARNING:
            minor_warnings.append(message)
        else:
            raise ValueError(f"未対応の検証重大度です: {severity}")

    metrics = financial_data.get("金融指標", financial_data)
    states = financial_data.get("評価状態", {})

    # 1. 必須の分析項目
    required_sections = [
        "企業の収益力",
        "株価水準",
        "財務健全性",
        "成長性",
        "競争優位性",
        "市場環境",
        "強みとリスク",
        "追加で必要な情報",
        "総合コメント",
    ]

    for section in required_sections:
        if section not in answer:
            add_issue(
                f"必須項目「{section}」が不足しています。",
                CRITICAL_ERROR,
            )

    # 2. 指示文の混入
    leaked_instructions = [
        "見出しの厳守ルール",
        "以下のルールに従って",
        "指示文",
        "プロンプト",
    ]

    for phrase in leaked_instructions:
        if phrase in answer:
            add_issue(
                "分析指示やルールが回答に混入している可能性があります。",
                CRITICAL_ERROR,
            )
            break

    # 3. 中国語表現の混入
    foreign_phrases = [
        "收益结构",
        "收益性",
        "风险",
        "收收益",
        "收益率",
    ]

    for phrase in foreign_phrases:
        if phrase in answer:
            add_issue(
                "日本語以外の表現が回答に混入している可能性があります。",
                MINOR_WARNING,
            )
            break

    # 4. 株価水準の比較データ
    valuation_comparison_data = (
        metrics.get("同業他社PER") is not None
        or metrics.get("同業他社PBR") is not None
    )

    if not valuation_comparison_data:
        risky_valuation_phrases = [
            r"割安(?:である|と判断|といえる|と考え)",
            r"割高(?:である|と判断|といえる|と考え)",
            r"同業他社より(?:高い|低い)",
            r"業界平均より(?:高い|低い)",
            r"PER.{0,20}(?:高値|低値|高い|低い)",
            r"PBR.{0,20}(?:高値|低値|高い|低い)",
            r"価値が(?:低い|高い)(?:可能性|と考え|といえる)",
            r"(?:低い|高い)価値(?:の可能性|がある)",
            r"株価.{0,30}価値が(?:低い|高い)",
            r"PER.{0,30}(?:価値が低い|価値が高い)",
            r"PBR.{0,30}(?:価値が低い|価値が高い)",
        ]

        for pattern in risky_valuation_phrases:
            if re.search(pattern, answer):
                add_issue(
                    "比較データがないのに株価水準を断定している可能性があります。",
                    CRITICAL_ERROR,
                )
                break

    # 5. 収益性の比較データ
    profitability_comparison_data = (
        metrics.get("同業他社ROE") is not None
        or metrics.get("同業他社営業利益率") is not None
        or metrics.get("業界平均ROE") is not None
        or metrics.get("業界平均営業利益率") is not None
    )

    if not profitability_comparison_data:
        positive_phrases = [
            "営業利益率が高い",
            "営業利益率は高水準",
            "収益力が高い",
            "収益力は高い",
            "収益構造が優れている",
            "収益構造が強い",
            "収益性が高い",
            "収益性が高く",
            "収益性は高い",
            "営業利益率も優れた状態",
            "営業利益率が優れた状態",
            "営業利益率は優れた状態",
            "営業利益率は強み",
            "ROEは強み",
            "高ROE・営業利益率",
            "高ROEと営業利益率",
            "高いROEと営業利益率",
        ]

        for phrase in positive_phrases:
            if phrase in answer:
                position = answer.find(phrase)
                surrounding = answer[
                    max(0, position - 15):
                    position + len(phrase) + 30
                ]

                if any(word in surrounding for word in [
                    "とはいえない",
                    "とは言えない",
                    "と判断できない",
                    "とは判断できない",
                    "評価できない",
                    "とは評価できない",
                    "比較できない",
                    "判断はできない",
                ]):
                    continue

                add_issue(
                    "同業他社との比較データなしに収益性を高く評価している可能性があります。",
                    CRITICAL_ERROR,
                )
                break

    # 6. 数値を根拠なく「強み」と断定していないか
    if not profitability_comparison_data:


        strength_patterns = [
            r"強み\s*[:：].{0,100}(?:高EPS|高いEPS|高営業利益率|高い営業利益率|高ROE|高いROE)",
            r"(?:EPS|営業利益率|ROE).{0,20}(?:が|は|を).{0,10}強み",
            r"(?:高EPS|高いEPS|高営業利益率|高い営業利益率).{0,20}強み",
            r"企業の収益性.{0,30}強みとして捉え",
            r"収益性.{0,20}強みとして(?:捉え|評価)",
            r"収益力.{0,20}(?:が|は).{0,10}強みである",
            r"収益性.{0,20}(?:が|は).{0,10}優れている",
            r"収益力.{0,20}優位性がある",
        ]

        for pattern in strength_patterns:
            if re.search(pattern, answer):
                add_issue(
                    "比較データがない数値を企業の強みと断定している可能性があります。",
                    CRITICAL_ERROR,
                )
                break
    # 7. 指標ごとに比較データの有無を確認する
    unsupported_high_patterns = {
        "EPS": (
            metrics.get("同業他社EPS") is not None,
            r"EPS\s*[:：]?\s*[0-9,.]+\s*[（(]高(?:値|水準)[）)]",
        ),
        "営業利益率": (
            (
                metrics.get("同業他社営業利益率") is not None
                or metrics.get("業界平均営業利益率") is not None
            ),
            r"営業利益率\s*[:：]?\s*[0-9,.]+\s*%\s*[（(]高(?:値|水準)[）)]",
        ),
        "ROE": (
            (
                metrics.get("同業他社ROE") is not None
                or metrics.get("業界平均ROE") is not None
            ),
            r"ROE\s*[:：]?\s*[0-9,.]+\s*%\s*[（(]高(?:値|水準)[）)]",
        ),
    }

    for metric, (has_comparison, pattern) in unsupported_high_patterns.items():
        if not has_comparison and re.search(pattern, answer):
            add_issue(
                f"{metric}に比較データがないのに、高値・高水準と評価している可能性があります。",
                CRITICAL_ERROR,
            )
    # 7.5 比較データなしの総合評価を検出する
    if not profitability_comparison_data:
        unsupported_profitability_patterns = [
            r"EPS.{0,30}(?:高水準である|高水準といえる|高水準と判断)",
            r"営業利益率.{0,30}(?:高水準である|高水準といえる|高水準と判断)",
            r"収益力.{0,30}(?:高水準である|高水準といえる|高水準と判断|優れていると判断|強みである)",
            r"収益力.{0,30}(?:強力|非常に高い|極めて高い)",
            r"(?:強力な|非常に高い|極めて高い).{0,15}(?:EPS|営業利益率)",
            r"(?:EPS|営業利益率).{0,15}(?:強力|非常に高い|極めて高い)",
        ]
        for pattern in unsupported_profitability_patterns:
            if re.search(pattern, answer):
                add_issue(
                    "比較データがないのに、総合コメントなどで収益力を高く評価している可能性があります。",
                    CRITICAL_ERROR,
                )
                break
    # 8. 不自然な日本語表現・根拠のない強調表現
    awkward_phrases = [
        "収益力は強調され",
        "収益力が強調され",
        "収益力を強調され",
        "収益力の強調",
        "倍率の強調",
        "成長性の強調",
        "営業利益の高水準",
        "EPSの高水準",
        "ROEの高水準",
    ]

    if any(phrase in answer for phrase in awkward_phrases):
        add_issue(
            "不自然な日本語、または根拠のない強調表現が使われている可能性があります。",
            MINOR_WARNING,
        )

    # 9. EPSの計算式を誤って説明していないか
    eps_wrong_patterns = [
        r"EPS.{0,30}株価\s*[÷/]\s*(?:利益|純利益)",
        r"株価\s*[÷/]\s*(?:利益|純利益).{0,20}EPS",
        r"EPS.{0,30}株価を.{0,15}(?:利益|純利益)で割",
    ]

    for pattern in eps_wrong_patterns:
        if re.search(pattern, answer):
            add_issue(
                "EPSの計算式を誤って説明している可能性があります。",
                CRITICAL_ERROR,
            )
            break

    # 9.5 BPSの誤説明を検出する
    bps_wrong_patterns = [
        r"BPS.{0,50}純資産に対する株価",
        r"BPS.{0,50}株価の高さ",
        r"BPS.{0,50}株価が純資産",
        r"BPS.{0,50}株価が1株当たり純資産",
        r"BPS.{0,50}株価.{0,20}倍",
        r"BPS.{0,50}株価.{0,20}割",
        r"BPS.{0,50}株価.{0,20}純資産.{0,20}倍",
    ]
    for pattern in bps_wrong_patterns:
        if re.search(pattern, answer):
            add_issue(
                "BPSを「1株当たり純資産」と異なる意味で説明している可能性があります。",
                CRITICAL_ERROR,
            )
            break
    # 9.6 VIX指数の誤変換を検出する
    if re.search(r"無価値\s*[:：]?\s*[0-9]", answer):
        add_issue(
            "VIX指数が誤った名称で表示されている可能性があります。",
            CRITICAL_ERROR,
        )
    # 9.7 指標の説明に不自然な表現がないか検出する
    unnatural_explanations = [
        r"営業利益率.{0,30}営業利益の強調",
        r"BPS.{0,30}財務健全性の強調",
        r"(?:強み|強みとして).{0,40}(?:EPS|営業利益率).{0,20}確認",
    ]

    for pattern in unnatural_explanations:
        if re.search(pattern, answer):
            add_issue(
                "金融指標の説明に不自然な表現が含まれている可能性があります。",
                MINOR_WARNING,
            )
            break
    # 10. ROEを財務健全性の根拠にしていないか
    roe_misuse = [
        r"ROE(?:\s*[（(]?\d+(?:\.\d+)?%?[）)]?)?\s*(?:は|が|を).{0,25}(?:財務健全性|財務基盤)",
        r"(?:財務健全性|財務基盤)(?:は|が|を).{0,25}ROE",
    ]

    for pattern in roe_misuse:
        if re.search(pattern, answer):
            add_issue(
                "ROEを財務健全性の直接的な根拠として扱っている可能性があります。",
                CRITICAL_ERROR,
            )
            break

    # 10.5 市場全体の動きだけで個別株価を予想していないか
    unsupported_stock_forecast_patterns = [
        r"市場環境.{0,50}株価の下落が予想される",
        r"市場全体.{0,50}株価の下落が予想される",
        r"市場環境.{0,50}株価の上昇が予想される",
        r"市場全体.{0,50}株価の上昇が予想される",
        r"株価は.{0,20}(?:上昇|下落)すると予想される",
    ]

    for pattern in unsupported_stock_forecast_patterns:
        if re.search(pattern, answer):
            add_issue(
                "個別企業の株価予想に十分な根拠がない可能性があります。",
                CRITICAL_ERROR,
            )
            break


    # 11. 未評価項目を肯定的に断定していないか
    unassessed_terms = {
        "財務健全性": [
            "優れた財務健全性",
            "財務基盤が強固",
            "財務健全性が高い",
        ],
        "成長性": [
            "高い成長性",
            "成長力が強い",
            "成長企業である",
        ],
        "競争優位性": [
            "強い競争優位性",
            "高い参入障壁",
            "確固たるブランド力",
        ],
        "市場環境": [
            "市場環境は良好",
            "市場が拡大している",
            "業界の成長が期待できる",
        ],
    }

    for category, phrases in unassessed_terms.items():
        if states.get(category) == "未評価":
            for phrase in phrases:
                if phrase in answer:
                    add_issue(
                        f"「{category}」は未評価ですが、肯定的に断定している可能性があります。",
                        CRITICAL_ERROR,
                    )
                    break
    # 11.5 市場データと総合コメントの評価矛盾を検出する
    market_names = [
        "日経平均",
        "TOPIX連動ETF",
        "NYダウ",
        "NASDAQ",
        "ドル円",
        "VIX指数",
        "米国10年国債利回り",
    ]

    displayed_market_count = sum(
        1 for name in market_names if name in answer
    )

    if displayed_market_count >= 5:
        if re.search(
            r"市場環境は未評価|市場環境.{0,15}評価できない",
            answer
        ):
            add_issue(
                "市場指標が複数表示されていますが、市場環境を未評価としている可能性があります。",
                CRITICAL_ERROR,
            )
    return _validation_result(issues, critical_errors, minor_warnings)


def validate_financial_numbers(answer, financial_data):
    """
    回答内の金融指標の数値が入力データと一致するか確認する。
    """

    issues = []
    critical_errors = []
    minor_warnings = []

    def add_issue(message, severity):
        issues.append(message)
        if severity == CRITICAL_ERROR:
            critical_errors.append(message)
        elif severity == MINOR_WARNING:
            minor_warnings.append(message)
        else:
            raise ValueError(f"未対応の検証重大度です: {severity}")

    metrics = financial_data.get("金融指標", financial_data)

    metric_patterns = {
        "PER": r"PER\s*[:：]?\s*([0-9,]+(?:\.[0-9]+)?)\s*倍?",
        "PBR": r"PBR\s*[:：]?\s*([0-9,]+(?:\.[0-9]+)?)\s*倍?",
        "ROE": r"ROE\s*[:：]?\s*([0-9,]+(?:\.[0-9]+)?)\s*%?",
        "営業利益率": r"営業利益率\s*[:：]?\s*([0-9,]+(?:\.[0-9]+)?)\s*%?",
    }

    for metric, pattern in metric_patterns.items():
        expected = metrics.get(metric)

        if expected is None:
            continue

        matches = re.findall(pattern, answer)

        if not matches:
            continue

        try:
            expected_value = float(expected)

            for match in matches:
                actual_value = float(match.replace(",", ""))

                if abs(actual_value - expected_value) > 0.05:
                    add_issue(
                        f"{metric}の数値が入力データと一致しません。",
                        CRITICAL_ERROR,
                    )
                    break

        except (ValueError, TypeError):
            add_issue(
                f"{metric}の数値を検証できませんでした。",
                CRITICAL_ERROR,
            )

    return _validation_result(issues, critical_errors, minor_warnings)
