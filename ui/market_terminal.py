import streamlit as st

from market_data.yahoo_finance import MarketSnapshot, YahooFinanceProvider


@st.cache_data(ttl=900, show_spinner=False)
def _load_market_snapshot() -> MarketSnapshot:
    return YahooFinanceProvider().get_market_snapshot()


def render_market_terminal() -> str | None:
    st.markdown(
        '<section class="market-panel"><h2>MARKET OBSERVATORY / YAHOO FINANCE</h2>',
        unsafe_allow_html=True,
    )
    if st.button("市場データを更新", key="refresh_market_data"):
        _load_market_snapshot.clear()

    with st.spinner("市場データを取得しています..."):
        snapshot = _load_market_snapshot()

    if snapshot.quotes:
        st.dataframe(
            [
                {
                    "市場": quote.name,
                    "シンボル": quote.symbol,
                    "終値": quote.close,
                    "前日比": (
                        f"{quote.change_percent:+.2f}%"
                        if quote.change_percent is not None
                        else "比較データなし"
                    ),
                    "通貨": quote.currency,
                    "市場日付": quote.market_date.isoformat(),
                }
                for quote in snapshot.quotes
            ],
            hide_index=True,
            width="stretch",
        )
        context = "Yahoo Financeの日次終値（リアルタイムではありません）:\n" + "\n".join(
            f"{quote.name} ({quote.symbol}): {quote.close:.4f} {quote.currency}, "
            f"市場日付 {quote.market_date.isoformat()}, "
            f"前日比 {quote.change_percent:+.2f}%"
            if quote.change_percent is not None
            else f"{quote.name} ({quote.symbol}): {quote.close:.4f} {quote.currency}, "
            f"市場日付 {quote.market_date.isoformat()}"
            for quote in snapshot.quotes
        )
        dates = ", ".join(
            f"{quote.name} {quote.market_date.isoformat()}" for quote in snapshot.quotes
        )
        st.caption(
            "出典: Yahoo Finance / 日次終値（リアルタイムではありません）"
            f" / 最終データ日: {dates}"
            f" / 取得時刻: {snapshot.retrieved_at.isoformat()}"
        )
    else:
        context = None
        st.error("Yahoo Financeから市場データを取得できませんでした。")

    for error in snapshot.errors:
        st.warning(error)
    st.markdown("</section>", unsafe_allow_html=True)
    return context
