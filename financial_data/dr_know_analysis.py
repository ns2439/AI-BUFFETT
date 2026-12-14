"""Dr. Know analysis for validated financial records."""

import json
import urllib.request
import urllib.error

from .repository import FinancialDataRepository
from .eps_calculator import calculate_basic_eps, EPSCalculationError


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3:1.7b"

def format_number(value, decimals=0):
    """Format a financial number with comma separators."""
    return f"{value:,.{decimals}f}"
def format_period_type(period_type):
    """Convert period type to a Japanese label."""
    labels = {
        "quarterly": "四半期",
        "half_year": "中間期",
        "nine_month": "第3四半期累計期間",
        "annual": "通期",
        "year_to_date": "年度累計期間",
        "other": "その他の期間",
    }
    return labels.get(period_type, "期間区分不明")
class DrKnowAnalysisError(ValueError):
    """Raised when a financial record cannot be analyzed safely."""

def build_fact_report(record, eps_result, status, issues):
    """Build the factual part of the report without using the LLM."""

    period_label = format_period_type(record.period.period_type.value)

    lines = [
        "===== Dr. Know 分析レポート =====",
        "",
        "■ 1. 登録データの概要",
        f"市場：{record.market.value}",
        f"企業識別子：{record.company_identifier}",
        f"対象期間：{record.period.start_date} ～ {record.period.end_date}",
        f"期間区分：{period_label}",
        f"会計基準：{record.accounting_standard}",
        f"連結区分：{record.consolidation_scope.value if record.consolidation_scope else '未登録'}",
        f"検証状態：{status}",
        "",
        "■ 2. 利益とEPS",
        f"利益：{format_number(eps_result.profit_amount)} {eps_result.currency}",
        f"平均株式数：{format_number(eps_result.average_shares)} 株",
        f"基本EPS：{format_number(eps_result.eps, 2)} {eps_result.currency}/株",
        "",
        "■ 3. 検証上の注意",
    ]

    if issues:
        lines.extend(f"・{issue}" for issue in issues)
    else:
        lines.append("特記事項はありません。")

    return "\n".join(lines)
def analyze_financial_record(db_path, record_id):
    """Analyze one saved financial record using Dr. Know."""

    repository = FinancialDataRepository(db_path)

    record = repository.get(record_id)
    if record is None:
        raise DrKnowAnalysisError("指定された金融データが見つかりません。")

    validation = repository.get_validation_info(record_id)
    if validation is None:
        raise DrKnowAnalysisError("検証情報を取得できません。")

    status = validation["status"]

    if status == "invalid":
        raise DrKnowAnalysisError(
            "検証エラーがあるため分析できません。"
        )

    if status not in ("valid", "warning"):
        raise DrKnowAnalysisError(
            "検証状態を確認できないため分析できません。"
        )

    try:
        eps_result = calculate_basic_eps(record)
    except EPSCalculationError as exc:
        raise DrKnowAnalysisError(
            f"EPSを安全に計算できないため分析できません：{exc}"
        ) from exc

    analysis_data = {
        "市場": record.market.value,
        "企業識別子": record.company_identifier,
        "対象期間": {
            "開始日": record.period.start_date.isoformat(),
            "終了日": record.period.end_date.isoformat(),
            "期間区分": record.period.period_type.value,
        },
        "検証状態": status,
        "検証上の注意": validation["issues"],
        "利益情報": {
            "定義": record.profit.definition,
            "測定区分": (
                record.profit.measure.value
                if record.profit.measure else None
            ),
            "期間基準": (
                record.profit.period_basis.value
                if record.profit.period_basis else None
            ),
            "通貨": record.profit.currency,
            "入力単位": (
                record.profit.unit.value
                if record.profit.unit else None
            ),
        },
        "計算済み基本EPS": {
            "数値": str(eps_result.eps),
            "通貨": eps_result.currency,
            "利益": str(eps_result.profit_amount),
            "平均株式数": str(eps_result.average_shares),
        },
        "会計基準": record.accounting_standard,
        "連結区分": (
            record.consolidation_scope.value
            if record.consolidation_scope else None
        ),
        "データ出典": record.data_source,
        "出典資料ID": record.source_document_id,
    }

    prompt = """
あなたはAI BUFFETTの投資分析アシスタント、Dr. Knowです。

あなたの役割は、登録された企業データについて、
数値を使わず、定性的な補足コメントだけを作成することです。

【厳守事項】
・金額、株式数、EPS、株価、比率などの数値を書かない。
・存在しない業績や企業情報を作らない。
・競争優位性や将来性を根拠なく断定しない。
・データ不足の場合は判断を保留する。
・投資判断を断定しない。
・自然で正確な日本語で回答する。

【出力内容】
1. データから考えられる分析上のポイント
2. 現時点で評価できないこと
3. 追加で確認すべき情報
4. Dr. Knowの総合コメント

数値の事実情報はPython側で別途表示します。
 """

    payload = {
        "model": MODEL_NAME,
        "system": (
            "あなたは厳密な金融分析アシスタントです。"
            "事実と推測を区別し、存在しない数値を作らないでください。"
        ),
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0,
            "num_predict": 2000,
        },
    }

    request_data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=request_data,
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise DrKnowAnalysisError(
            f"Ollamaに接続できませんでした：{exc}"
        ) from exc

    answer = result.get("response", "").strip()

    if not answer:
        raise DrKnowAnalysisError(
            "Dr. Knowから有効な回答を取得できませんでした。"
        )

    fact_report = build_fact_report(
        record,
        eps_result,
        status,
        validation["issues"],
    )

    final_report = (
        fact_report
        + "\n\n■ 4. Dr. Knowの定性的コメント\n"
        + answer
    )

    return final_report