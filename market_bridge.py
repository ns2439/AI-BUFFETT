from buffett_market_data import get_market_data
from market_analysis import analyze_market
from dr_know import analyze_with_dr_know


def build_integrated_analysis(financial_data):

    """
    企業の財務データと市場環境データを統合する。
    """

    # 市場データを取得
    market_data = get_market_data()

    # 市場環境をPythonで評価
    market_analysis = analyze_market(market_data)

    # 企業データと市場データを統合
    integrated_data = {
        "企業分析データ": financial_data,
        "市場分析データ": market_analysis,
    }

    return integrated_data


def analyze_company_with_market(financial_data):
    """市場環境データを取得し、Dr. Knowに渡して企業分析する。"""
    integrated_data = build_integrated_analysis(financial_data)
    market_context = integrated_data["市場分析データ"]
    return analyze_with_dr_know(financial_data, market_context)


if __name__ == "__main__":

    import json

    test_data = {
        "企業名": "テスト企業",
        "PER": 15.0,
        "PBR": 1.5,
        "ROE": 10.0,
        "営業利益率": 8.0,
    }

    result = build_integrated_analysis(test_data)

    print(json.dumps(
        result,
        ensure_ascii=False,
        indent=2,
    ))
