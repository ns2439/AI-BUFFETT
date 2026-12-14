"""Interactive EDINET import for the reviewed Kioxia IFRS annual filing."""

from datetime import datetime
from pathlib import Path

from financial_data.edinet_client import EdinetAPIError, EdinetClient
from financial_data.edinet_converter import (
    EdinetConversionError,
    convert_kioxia_ifrs_annual,
)
from financial_data.edinet_parser import (
    EdinetParseError,
    parse_kioxia_ifrs_annual,
    verify_basic_eps,
)
from financial_data.repository import FinancialDataRepository


TARGET_EDINET_CODE = "E35948"
TARGET_COMPANY_NAME = "キオクシアホールディングス株式会社"
TARGET_DOCUMENT_TYPE = "120"


def find_kioxia_annual_documents(documents):
    """Return only the reviewed Kioxia annual-report document type."""
    return [
        document
        for document in documents
        if document.get("edinetCode") == TARGET_EDINET_CODE
        and str(document.get("docTypeCode", "")) == TARGET_DOCUMENT_TYPE
        and document.get("docID")
    ]


def run_edinet_import(repository=None):
    """Run the confirmation-based EDINET import workflow."""
    print("\n===== EDINET決算データ取り込み =====")
    print("対応対象：キオクシア IFRS連結年次報告書")
    print("※現段階では他社・他形式の書類には対応していません。")

    if repository is None:
        db_path = Path(__file__).resolve().parent.parent / "ai_buffett.db"
        repository = FinancialDataRepository(db_path)

    target_date = input(
        "\n書類の提出日を入力してください（YYYY-MM-DD）："
    ).strip()

    try:
        datetime.strptime(target_date, "%Y-%m-%d")
    except ValueError:
        print("日付の形式が正しくありません。YYYY-MM-DDで入力してください。")
        return

    try:
        client = EdinetClient()
        print("\nEDINETから書類一覧を取得しています...")
        documents = client.list_documents(target_date)
        candidates = find_kioxia_annual_documents(documents)

        if not candidates:
            print("指定日に対象となるキオクシア年次報告書はありません。")
            return

        print(f"\n対象候補：{len(candidates)}件")

        for index, document in enumerate(candidates, start=1):
            print("--------------------------------")
            print(f"候補番号：{index}")
            print(f"企業名：{document.get('filerName', '不明')}")
            print(f"EDINETコード：{document.get('edinetCode')}")
            print(f"書類ID：{document.get('docID')}")
            print(f"書類種別：{document.get('docTypeCode')}")
            print(f"提出日時：{document.get('submitDateTime', '不明')}")
            print(f"書類概要：{document.get('docDescription', '不明')}")

        if len(candidates) != 1:
            print(
                "\n候補が複数あるため、自動選択しません。"
                "現在の取り込み処理では安全のため中止します。"
            )
            return

        document = candidates[0]
        document_id = document["docID"]

        if repository.exists_source_document(
            "EDINET", TARGET_EDINET_CODE, document_id
        ):
            print("\nこの書類はすでに登録されています。取り込みを中止します。")
            return

        confirmation = input(
            "\nこの書類をダウンロードして解析しますか？（y/N）："
        ).strip().lower()

        if confirmation != "y":
            print("取り込みをキャンセルしました。")
            return

        print("\nEDINETから書類をダウンロードしています...")
        archive = client.download_document(document_id)

        print("XBRLを解析しています...")
        parsed = parse_kioxia_ifrs_annual(archive, document_id)

        verification = verify_basic_eps(parsed)
        print("\n===== 基本EPS照合結果 =====")
        print(f"計算値：{verification.calculated_basic_eps}")
        print(f"公表値：{verification.reported_basic_eps}")
        print(f"差額：{verification.difference}")
        print(f"照合結果：{'一致' if verification.is_match else '不一致'}")

        if not verification.is_match:
            print("EPSが一致しないため、登録しません。")
            return

        submit_datetime = document.get("submitDateTime")
        if not submit_datetime:
            print("提出日時が取得できないため、登録しません。")
            return

        published_at = datetime.strptime(
            submit_datetime, "%Y-%m-%d %H:%M"
        )
        retrieved_at = datetime.now()

        record = convert_kioxia_ifrs_annual(
            parsed,
            published_at=published_at,
            retrieved_at=retrieved_at,
        )

        print("\n===== 登録前確認 =====")
        print(f"企業識別子：{record.company_identifier}")
        print(f"会計基準：{record.accounting_standard}")
        print(f"決算期末：{record.period.end_date}")
        print(f"親会社帰属利益：{record.profit.amount:,} 円")
        print(f"基本EPS：{record.reported_basic_eps.amount} 円")
        print("データ検証：正常")

        if repository.exists_source_document(
            "EDINET", TARGET_EDINET_CODE, document_id
        ):
            print("\n確認中に同じ書類が登録されました。保存を中止します。")
            return

        confirmation = input(
            "\nこの金融データをデータベースに登録しますか？（y/N）："
        ).strip().lower()

        if confirmation != "y":
            print("登録をキャンセルしました。")
            return

        record_id = repository.save(record)
        print(f"\n登録が完了しました。レコードID：{record_id}")

    except (
        EdinetAPIError,
        EdinetParseError,
        EdinetConversionError,
        ValueError,
        KeyError,
    ) as error:
        print(f"\nEDINET取り込みを中止しました：{error}")
