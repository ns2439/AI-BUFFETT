import streamlit as st


DEMO_MARKET_ROWS = [
    ("N225", "39,524.1", "+0.38%"),
    ("TOPIX", "2,748.9", "+0.31%"),
    ("S&P 500", "5,823.52", "+0.56%"),
    ("NASDAQ", "18,847.9", "+0.74%"),
    ("USD/JPY", "148.32", "-0.12%"),
]


def render_market_terminal() -> None:
    rows = "".join(
        f"<tr><td>{name}</td><td>{value}</td>"
        f"<td class='market-up'>{change}</td></tr>"
        for name, value, change in DEMO_MARKET_ROWS
    )
    st.markdown(
        f"""
        <section class="market-panel">
          <h2>MARKET OBSERVATORY / DEMO FEED</h2>
          <table class="market-table">
            <thead>
              <tr><th>INDEX</th><th>LEVEL</th><th>CHANGE</th></tr>
            </thead>
            <tbody>{rows}</tbody>
          </table>
          <p class="demo-note">
            ● デモデータ<br>
            外部API未接続のため、値は固定サンプルです。リアルタイム情報ではありません。
          </p>
        </section>
        """,
        unsafe_allow_html=True,
    )
