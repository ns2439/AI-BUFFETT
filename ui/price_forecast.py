from datetime import date

import streamlit as st

from analysis.price_forecast import (
    ForecastInputError,
    forecast_price_scenarios,
    parse_closing_prices,
)
from market_data.yahoo_finance import MarketDataError, PriceHistory, YahooFinanceProvider


@st.cache_data(ttl=3600, show_spinner=False)
def _load_yahoo_history(symbol: str) -> PriceHistory:
    return YahooFinanceProvider().get_price_history(symbol)


def render_price_forecast() -> None:
    with st.expander("投資予想 / PRICE SCENARIO", expanded=False):
        if "forecast_as_of_date" not in st.session_state:
            st.session_state["forecast_as_of_date"] = date.today()
        if "forecast_currency" not in st.session_state:
            st.session_state["forecast_currency"] = ""

        st.markdown(
            "Yahoo Financeから調整後日次終値を取得するか、価格履歴を手入力して参考シナリオを試算します。"
            "手入力データの提供元は検証できません。"
        )
        symbol = st.text_input("銘柄コード（例: 7203.T / AAPL）", key="forecast_symbol")
        if st.button("Yahoo Financeから調整後終値を取得", key="fetch_yahoo_history"):
            try:
                with st.spinner("Yahoo Financeから価格履歴を取得しています..."):
                    history = _load_yahoo_history(symbol)
            except MarketDataError as exc:
                st.error(str(exc))
            else:
                raw_history = "\n".join(
                    f"{price:.8f}".rstrip("0").rstrip(".") for price in history.closes
                )
                st.session_state["forecast_closes"] = raw_history
                st.session_state["forecast_yahoo_history"] = raw_history
                st.session_state["forecast_yahoo_symbol"] = history.symbol
                st.session_state["forecast_as_of_date"] = history.market_date
                if history.currency:
                    st.session_state["forecast_currency"] = history.currency
                if history.metadata_error:
                    st.warning(history.metadata_error)
                st.success(
                    f"{history.symbol}: {len(history.closes)}件の調整後終値を取得しました。"
                    f" 最終データ日: {history.market_date.isoformat()} / "
                    f"取得時刻: {history.retrieved_at.isoformat()}"
                )
        currency_code = st.text_input(
            "通貨コード（任意・表示用）",
            max_chars=6,
            key="forecast_currency",
        )

        raw_prices = st.text_area(
            "営業日の日次終値（古い順、1行に1価格、最低30件）",
            placeholder="例:\n100.0\n101.2\n99.8\n...",
            height=180,
            key="forecast_closes",
        )
        as_of_date = st.date_input(
            "最終終値の日付",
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

        yahoo_prices = st.session_state.get("forecast_yahoo_history")
        yahoo_symbol = st.session_state.get("forecast_yahoo_symbol")
        data_source = (
            "Yahoo Finance（調整後日次終値）"
            if raw_prices == yahoo_prices and symbol.strip().upper() == yahoo_symbol
            else "手入力データ（提供元未確認）"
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
                - Yahoo Financeから取得した調整後終値は分割・配当調整済みですが、手入力データは自動検証・補正しません。
                - 30件未満の履歴、14日を超えて古い最終終値、または不正な価格では試算しません。
                - Yahoo Financeデータは日次で、リアルタイムではありません。売買判断・購入推奨も行いません。
                """
            )
