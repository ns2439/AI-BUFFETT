
import database

from pathlib import Path

from financial_data.repository import FinancialDataRepository

from financial_data.entry import run_entry
from financial_data.edinet_import import run_edinet_import

from financial_data.dr_know_analysis import (
    analyze_financial_record,
    DrKnowAnalysisError,
)

from financial_engine import calculate_financials

from analysis_rules import build_analysis

from market_bridge import analyze_company_with_market

def register_company():
    print("\n===== 企業データ登録 =====")
    name = input("企業名：").strip()

    if not name:
        print("企業名を入力してください。")
        return

    try:
        stock_price = float(input("株価（円）："))
        shares = float(input("発行済株式数（株）："))
        revenue = float(input("売上高（円）："))
        operating_profit = float(input("営業利益（円）："))
        net_income = float(input("純利益（円）："))
        equity = float(input("純資産（円）："))

        if min(stock_price, shares, revenue, operating_profit, equity) < 0:
            print("株価・株式数・売上高・営業利益・純資産は0以上で入力してください。")
            return

        if shares == 0:
            print("発行済株式数は0より大きい必要があります。")
            return

        database.save_company(
            name, stock_price, shares, revenue,
            operating_profit, net_income, equity
        )

    except ValueError:
        print("数値の入力に誤りがあります。")


def get_financial_data():
    print("\n===== 分析する企業を選択 =====")
    name = input("企業名：").strip()

    company = database.get_company(name)

    if company is None:
        print("企業データが見つかりません。")
        return None

    name, stock_price, shares, revenue, operating_profit, net_income, equity = company

    result = calculate_financials(
        stock_price, shares, revenue,
        operating_profit, net_income, equity
    )

    result["企業名"] = name
    return result


def analyze_company():
    print("\n===== 保存企業の分析 =====")
    result = get_financial_data()

    if result is None:
        return

    print("\n================================")
    print(f"企業名：{result['企業名']}")
    print("===== 金融分析結果 =====")

    for key, value in result.items():
        if key == "企業名":
            continue
        if value is None:
            print(f"{key}：計算不可")
        elif key in ("ROE", "営業利益率"):
            print(f"{key}：{value:.2f}%")
        elif key in ("PER", "PBR"):
            print(f"{key}：{value:.2f}倍")
        else:
            print(f"{key}：{value:,.2f}円")

    print("================================")


def dr_know_analysis():
    print("\n===== Dr. Know AI分析 =====")

    financial_data = get_financial_data()

    if financial_data is None:
        return

    print("\n分析材料を作成しています...")

    report = build_analysis(financial_data)

    print("Dr. Knowが分析しています...")
    answer = analyze_company_with_market(report)
    print("\n================================")
    print(f"企業名：{financial_data['企業名']}")
    print("===== Dr. Know 分析レポート =====")
    print(answer)
    print("================================")

def register_financial_record():
    print("\n===== 新しい金融データ登録 =====")
    run_entry()

def list_financial_records():
    print("\n===== 新しい金融データ一覧 =====")

    db_path = Path(__file__).resolve().parent / "ai_buffett.db"
    repository = FinancialDataRepository(db_path)
    records = repository.list_records()

    if not records:
        print("登録された金融データはありません。")
        return

    for record in records:
        print("--------------------------------")
        print(f"レコードID：{record['id']}")
        print(f"市場：{record['market']}")
        print(f"企業識別子：{record['company_identifier']}")
        print(f"決算期末日：{record['period_end_date']}")
        print(f"検証状態：{record['validation_status']}")
        print(f"登録日時：{record['created_at']}")

    print("================================")

def dr_know_financial_record_analysis():
    print("\n===== 新しい金融データのDr. Know分析 =====")

    db_path = Path(__file__).resolve().parent / "ai_buffett.db"
    repository = FinancialDataRepository(db_path)
    records = repository.list_records()

    if not records:
        print("分析できる金融データがありません。")
        return

    print("\n===== 分析対象一覧 =====")

    for record in records:
        print("--------------------------------")
        print(f"レコードID：{record['id']}")
        print(f"市場：{record['market']}")
        print(f"企業識別子：{record['company_identifier']}")
        print(f"決算期末日：{record['period_end_date']}")
        print(f"検証状態：{record['validation_status']}")

    print("--------------------------------")

    selected_id = input("分析するレコードIDを入力してください：").strip()

    try:
        record_id = int(selected_id)
    except ValueError:
        print("レコードIDは数字で入力してください。")
        return

    if not any(record["id"] == record_id for record in records):
        print("指定されたレコードIDは一覧にありません。")
        return

    try:
        print("\nDr. Knowが分析しています...")
        answer = analyze_financial_record(db_path, record_id)
    except DrKnowAnalysisError as error:
        print(f"\n分析できませんでした：{error}")
        return

    print("\n================================")
    print("===== Dr. Know 分析レポート =====")
    print(answer)
    print("================================")

def main():
    database.initialize_db()

    while True:
        print("\n================================")
        print("          AI BUFFETT")
        print("           Dr. Know")
        print("================================")
        print("1. 企業データを登録")
        print("2. 登録企業一覧")
        print("3. 保存した企業を分析")
        print("4. 終了")
        print("5. Dr. KnowによるAI分析")
        print("6. 新しい金融データを登録")
        print("7. 新しい金融データ一覧")
        print("8. 新しい金融データをDr. Knowで分析")
        print("9. EDINETから決算データを取り込む")
        choice = input("\n選択してください：").strip()

        if choice == "1":
            register_company()
        elif choice == "2":
            database.list_companies()
        elif choice == "3":
            analyze_company()
        elif choice == "4":
            print("AI BUFFETTを終了します。")
            break
        elif choice == "5":
            dr_know_analysis()
        elif choice == "6":
            register_financial_record()
        elif choice == "7":
            list_financial_records()
        elif choice == "8":
            dr_know_financial_record_analysis()
        elif choice == "9":
            run_edinet_import()
        else:
            print("1～9の番号を入力してください。")

if __name__ == "__main__":
    main()
