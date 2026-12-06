import pandas as pd
import streamlit as st

from analysis.price_forecast import (
    ForecastInputError,
    forecast_price_scenarios,
)
from market_data.yahoo_finance import MarketDataError, PriceHistory, YahooFinanceProvider


@st.cache_data(ttl=3600, show_spinner=False)
def _load_yahoo_history(symbol: str) -> PriceHistory:
    return YahooFinanceProvider().get_price_history(symbol)


def render_price_forecast() -> None:
    with st.expander("投資予想 / PRICE SCENARIO", expanded=False):
        st.markdown(
            "銘柄コードからYahoo Financeの調整後価格を取得し、同じデータをチャート表示と参考シナリオに使用します。"
            "日次終値の手入力やチャート画像の読み取りは行いません。"
        )
        symbol = st.text_input("銘柄コード（例: 7203.T / AAPL）", key="forecast_symbol")
        if st.button("価格チャートを取得・更新", key="fetch_yahoo_history"):
            st.session_state.pop("forecast_history", None)
            try:
                with st.spinner("Yahoo Financeから価格履歴を取得しています..."):
                    _load_yahoo_history.clear()
                    history = _load_yahoo_history(symbol)
            except MarketDataError as exc:
                st.error(str(exc))
            else:
                st.session_state["forecast_history"] = history
                if history.metadata_error:
                    st.warning(history.metadata_error)
                st.success(
                    f"{history.symbol}: {len(history.closes)}件の調整後価格を取得しました。"
                    f" 最終データ日: {history.market_date.isoformat()} / "
                    f"取得時刻: {history.retrieved_at.isoformat()}"
                )

        history = st.session_state.get("forecast_history")
        if not isinstance(history, PriceHistory) or history.symbol != symbol.strip().upper():
            st.info("銘柄コードを入力し、価格チャートを取得してください。")
            return

        chart = pd.DataFrame(
            {"調整後終値": history.closes},
            index=pd.DatetimeIndex(history.dates, name="日付"),
        )
        st.subheader(f"{history.symbol} / 1Y ADJUSTED PRICE")
        st.line_chart(chart, height=300)
        currency = f" {history.currency}" if history.currency else ""
        st.caption(
            f"出典: {history.source} / データ日: {history.market_date.isoformat()} / "
            f"通貨: {history.currency or '未取得'} / 取得時刻: {history.retrieved_at.isoformat()}"
        )
        st.metric("最新の調整後終値", f"{history.closes[-1]:,.2f}{currency}")

        horizon = st.slider(
            "試算期間（営業日）",
            min_value=1,
            max_value=252,
            value=63,
            help="1年を約252営業日として扱います。",
            key="forecast_horizon",
        )
        if st.button("チャートのデータから価格シナリオを試算", key="calculate_price_forecast"):
            try:
                forecast = forecast_price_scenarios(
                    history.closes,
                    horizon_trading_days=horizon,
                    as_of_date=history.market_date,
                    data_source=history.source,
                )
            except ForecastInputError as exc:
                st.error(str(exc))
            else:
                st.text(
                    f"{history.symbol} / 基準日 {forecast.as_of_date.isoformat()} / "
                    f"観測値 {forecast.observation_count}件 / 出典 {forecast.data_source}"
                )
                weak, median, strong = st.columns(3)
                weak.metric("弱気シナリオ（10%点）", f"{forecast.p10:,.2f}{currency}")
                median.metric("中央値（50%点）", f"{forecast.p50:,.2f}{currency}")
                strong.metric("強気シナリオ（90%点）", f"{forecast.p90:,.2f}{currency}")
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
                - Yahoo Financeから取得した調整後価格を、表示チャートと計算の両方に使用します。
                - 30件未満の履歴、14日を超えて古い最終終値、または不正な価格では試算しません。
                - Yahoo Financeデータは日次で、リアルタイムではありません。売買判断・購入推奨も行いません。
                """
            )
