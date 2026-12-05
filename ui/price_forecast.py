from datetime import date

import streamlit as st

from analysis.price_forecast import (
    ForecastInputError,
    forecast_price_scenarios,
    parse_closing_prices,
)


def render_price_forecast() -> None:
    with st.expander("投資予想 / PRICE SCENARIO", expanded=False):
        st.markdown(
            "利用者が入力した日次終値だけから、過去リターンを使った参考シナリオを試算します。"
            "欠損のない連続した営業日の終値を入力してください。実データAPIには接続していません。"
        )
        ticker, currency = st.columns(2)
        with ticker:
            symbol = st.text_input("銘柄名・コード（任意）", key="forecast_symbol")
        with currency:
            currency_code = st.text_input(
                "通貨コード（表示用）",
                value="JPY",
                max_chars=6,
                key="forecast_currency",
            )
        data_source = st.text_input(
            "価格データの出典（必須）",
            placeholder="例: 取引所、データ提供会社、出典URL",
            max_chars=160,
            key="forecast_data_source",
        )

        raw_prices = st.text_area(
            "営業日の日次終値（古い順、1行に1価格、最低30件）",
            placeholder="例:\n100.0\n101.2\n99.8\n...",
            height=180,
            key="forecast_closes",
        )
        as_of_date = st.date_input(
            "最終終値の日付",
            value=date.today(),
            max_value=date.today(),
            key="forecast_as_of_date",
        )
        horizon = st.slider(
            "試算期間（営業日）",
            min_value=1,
            max_value=252,
            value=63,
            help="1年を約252営業日として扱います。",
            key="forecast_horizon",
        )

        if st.button("価格シナリオを試算", key="calculate_price_forecast"):
            try:
                prices = parse_closing_prices(raw_prices)
                forecast = forecast_price_scenarios(
                    prices,
                    horizon_trading_days=horizon,
                    as_of_date=as_of_date,
                    data_source=data_source,
                )
            except ForecastInputError as exc:
                st.error(str(exc))
            else:
                label = symbol.strip() or "銘柄未指定"
                code = currency_code.strip().upper()
                if code and (len(code) != 3 or not code.isascii() or not code.isalpha()):
                    st.error("通貨コードは3文字の英字で入力してください（例: JPY、USD）。")
                    return
                suffix = f" {code}" if code else ""
                st.text(
                    f"{label} / 基準日 {forecast.as_of_date.isoformat()} / "
                    f"終値 {forecast.observation_count}件 / 出典 {forecast.data_source} / 最新終値 "
                    f"{forecast.last_close:,.2f}{suffix}"
                )
                weak, median, strong = st.columns(3)
                weak.metric("弱気シナリオ（10%点）", f"{forecast.p10:,.2f}{suffix}")
                median.metric("中央値（50%点）", f"{forecast.p50:,.2f}{suffix}")
                strong.metric("強気シナリオ（90%点）", f"{forecast.p90:,.2f}{suffix}")
                st.caption(
                    f"{forecast.horizon_trading_days}営業日後の確率シナリオ。"
                    f"過去の日次平均対数リターン: {forecast.mean_daily_log_return:.3%} / "
                    f"日次変動率: {forecast.daily_log_return_volatility:.3%}"
                )

        with st.expander("計算方法と重要な注意事項"):
            st.markdown(
                """
                - 終値の対数変化率を独立な正規分布とみなし、その平均と標準偏差が将来も一定と仮定して計算します。
                - 10・50・90%点は仮定に基づくシナリオ範囲で、実際の将来価格や信頼区間を保証しません。
                - 欠損営業日や株式分割などの影響は自動検出・補正しません。入力データの内容を確認してください。
                - 30件未満の履歴、14日を超えて古い最終終値、または不正な価格では試算しません。
                - 固定デモ価格や外部データは使用せず、売買判断・購入推奨も行いません。
                """
            )
