"""Interactive entry point for source-verified financial records."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from financial_data.base import (
    AverageShares,
    ConsolidationScope,
    EPSBasis,
    FinancialDataRecord,
    Market,
    MoneyUnit,
    PerShareUnit,
    PerShareValue,
    PeriodType,
    Profit,
    ProfitMeasure,
    ProfitPeriodBasis,
    ReportingPeriod,
    ShareCountMeasure,
    ShareUnit,
)
from financial_data.data_validator import validate_financial_data
from financial_data.repository import FinancialDataRepository


DB_PATH = Path(__file__).resolve().parent.parent / "ai_buffett.db"


def ask_text(label, required=True):
    while True:
        value = input(f"{label}: ").strip()
        if value or not required:
            return value or None
        print("この項目は必須です。")


def ask_decimal(label, optional=False):
    while True:
        value = input(f"{label}: ").strip()
        if optional and not value:
            return None
        try:
            number = Decimal(value)
            if not number.is_finite():
                print("有限の数値を入力してください（NaN・Infinityは使用できません）。")
                continue
            return number
        except InvalidOperation:
            print("数値を入力してください。")


def ask_date(label):
    while True:
        value = input(f"{label}（YYYY-MM-DD）: ").strip()
        try:
            return date.fromisoformat(value)
        except ValueError:
            print("日付の形式を確認してください。")


def ask_datetime(label, optional=False):
    while True:
        value = input(f"{label}（YYYY-MM-DD または日時、空欄可）: ").strip()
        if optional and not value:
            return None
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            print("例：2026-05-15 または 2026-05-15T15:00:00")


def ask_choice(label, enum_type):
    choices = list(enum_type)
    print(f"\n{label}")
    for number, choice in enumerate(choices, 1):
        print(f"  {number}) {choice.value}")

    while True:
        value = input("番号: ").strip()
        try:
            index = int(value) - 1
            if 0 <= index < len(choices):
                return choices[index]
        except ValueError:
            pass
        print("一覧にある番号を入力してください。")


def ask_yes_no(label):
    while True:
        value = input(f"{label}（y/n）: ").strip().lower()
        if value in ("y", "yes"):
            return True
        if value in ("n", "no"):
            return False
        print("y または n で回答してください。")


def ask_eps(label, basis, period, currency):
    amount = ask_decimal(f"{label}（不明・未入力なら空欄）", optional=True)
    if amount is None:
        return None

    unit = ask_choice(f"{label}の単位", PerShareUnit)
    return PerShareValue(
        amount=amount,
        currency=currency,
        unit=unit,
        basis=basis,
        period=period,
    )


def create_record():
    print("\n===== AI BUFFETT 財務データ登録 =====")
    print("入力を中止する場合は Ctrl+C を押してください。")

    market = ask_choice("市場", Market)
    company_id = ask_text("企業識別子（証券コード・ティッカー等）")

    print("\n--- 決算期間 ---")
    start_date = ask_date("開始日")
    while True:
        end_date = ask_date("終了日")
        if end_date >= start_date:
            break
        print("終了日は開始日と同じ日、またはそれ以降の日付にしてください。")
    period_type = ask_choice("決算区分", PeriodType)

    period = ReportingPeriod(
        start_date=start_date,
        end_date=end_date,
        period_type=period_type,
    )

    print("\n--- 会計情報 ---")
    accounting_standard = ask_text(
        "会計基準（例：J-GAAP / IFRS / US-GAAP）"
    )
    consolidation_scope = ask_choice(
        "連結・単体区分", ConsolidationScope
    )

    print("\n--- 利益情報 ---")
    print("基本EPSの分子として使える利益であることを出典で確認してください。")
    profit_amount = ask_decimal("利益金額")
    profit_currency = ask_text("通貨コード（例：JPY / USD）").upper()
    profit_unit = ask_choice("利益金額の単位", MoneyUnit)
    profit_definition = ask_text("利益の定義（資料に記載された名称）")
    profit_period_basis = ask_choice(
        "利益の期間区分", ProfitPeriodBasis
    )
    profit_source_id = ask_text("利益項目の出典ID・項目コード")
    mapping_verified = ask_yes_no(
        "この利益項目が基本EPSの分子に対応すると資料で確認しましたか"
    )

    profit = Profit(
        amount=profit_amount,
        definition=profit_definition,
        currency=profit_currency,
        unit=profit_unit,
        period=period,
        measure=ProfitMeasure.VERIFIED_BASIC_EPS_NUMERATOR,
        source_measure_id=profit_source_id,
        source_mapping_verified=mapping_verified,
        company_identifier=company_id,
        accounting_standard=accounting_standard,
        consolidation_scope=consolidation_scope,
        period_basis=profit_period_basis,
    )

    print("\n--- 平均株式数 ---")
    print("基本EPSの計算に使われた期中平均普通株式数を入力してください。")
    shares_amount = ask_decimal("期中平均株式数")
    shares_unit = ask_choice("株式数の単位", ShareUnit)
    shares_source_id = ask_text("平均株式数の出典ID・項目コード")

    average_shares = AverageShares(
        amount=shares_amount,
        unit=shares_unit,
        period=period,
        measure=ShareCountMeasure.BASIC_WEIGHTED_AVERAGE_COMMON,
        source_measure_id=shares_source_id,
        company_identifier=company_id,
        accounting_standard=accounting_standard,
        consolidation_scope=consolidation_scope,
    )

    print("\n--- EPS情報（任意） ---")
    basic_eps = ask_eps(
        "公表基本EPS", EPSBasis.BASIC, period, profit_currency
    )
    diluted_eps = ask_eps(
        "公表希薄化後EPS", EPSBasis.DILUTED, period, profit_currency
    )

    print("\n--- 出典情報 ---")
    data_source = ask_text("データ取得元（例：EDINET / SEC）")
    source_document_id = ask_text("決算資料・提出書類の識別ID")
    published_at = ask_datetime("公表日時", optional=True)

    return FinancialDataRecord(
        market=market,
        company_identifier=company_id,
        period=period,
        profit=profit,
        average_shares=average_shares,
        accounting_standard=accounting_standard,
        consolidation_scope=consolidation_scope,
        data_source=data_source,
        source_document_id=source_document_id,
        published_at=published_at,
        retrieved_at=datetime.now().astimezone(),
        reported_basic_eps=basic_eps,
        diluted_eps=diluted_eps,
    )



def show_record_summary(record):
    """保存前に入力内容を表示する。"""
    print("\n===== 保存前の入力内容確認 =====")
    print(f"市場：{record.market.value}")
    print(f"企業識別子：{record.company_identifier}")
    print(f"決算期間：{record.period.start_date} ～ {record.period.end_date}")
    print(f"決算区分：{record.period.period_type.value}")
    print(f"会計基準：{record.accounting_standard}")
    print(f"連結・単体：{record.consolidation_scope.value}")

    print("\n--- 利益情報 ---")
    print(f"利益金額：{record.profit.amount}")
    print(f"通貨：{record.profit.currency}")
    print(f"単位：{record.profit.unit.value}")
    print(f"利益の定義：{record.profit.definition}")

    print("\n--- 株式数情報 ---")
    print(f"加重平均株式数：{record.average_shares.amount}")
    print(f"単位：{record.average_shares.unit.value}")

    print("\n--- EPS情報 ---")
    basic_eps = record.reported_basic_eps
    diluted_eps = record.diluted_eps

    if basic_eps is not None:
        print(f"基本EPS：{basic_eps.amount} {basic_eps.currency}／株")
    else:
        print("基本EPS：未登録")

    if diluted_eps is not None:
        print(f"希薄化後EPS：{diluted_eps.amount} {diluted_eps.currency}／株")
    else:
        print("希薄化後EPS：未登録")

    print("\n--- 出典情報 ---")
    print(f"データ出典：{record.data_source}")
    print(f"資料識別子：{record.source_document_id}")
    print(f"公表日時：{record.published_at}")


def run_entry():
    try:
        record = create_record()
    except (KeyboardInterrupt, EOFError):
        print("\n入力を中止しました。データは保存されていません。")
        return
    show_record_summary(record)

    if not ask_yes_no("この入力内容で検証を進めますか"):
        print("登録を中止しました。")
        return
    print("\n===== 入力データの検証 =====")
    result = validate_financial_data(record)

    for issue in result.issues:
        severity = getattr(issue.severity, "value", issue.severity)
        print(f"[{severity}] {issue.code}: {issue.message}")

    if result.errors:
        print("\nエラーがあるため、保存を中止しました。")
        return

    if result.warnings:
        print("\n警告があります。内容を確認してください。")
        if not ask_yes_no("警告を理解したうえで保存しますか"):
            print("保存を中止しました。")
            return
    else:
        print("検証結果：問題ありません。")

    if not ask_yes_no("この内容をデータベースに保存しますか"):
        print("保存を中止しました。")
        return

    try:
        repository = FinancialDataRepository(DB_PATH)
        record_id = repository.save(record)
        print("\n===== 保存後の確認 =====")
        print(f"レコードID：{record_id}")
        print("データベースへの保存処理が完了しました。")

        saved = repository.get(record_id)
        validation_info = repository.get_validation_info(record_id)

        if saved is None:
            print("保存後の復元確認：未完了")
            print("データは保存済みの可能性があります。重複登録を避けるため、再登録せず確認してください。")
            return

        print(f"企業識別子：{saved.company_identifier}")

        if validation_info is None:
            print("検証状態：取得できませんでした")
        else:
            print(f"検証状態：{validation_info.get('status', '不明')}")

        print("保存したデータを正常に復元できました。")

    except Exception as error:
        print(f"\n保存処理でエラーが発生しました：{error}")


if __name__ == "__main__":
    run_entry()
