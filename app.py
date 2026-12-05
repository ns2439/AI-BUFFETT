from pathlib import Path

import streamlit as st

from ai.dr_know import DemoDrKnow
from ui.crt_screen import apply_crt_styles
from ui.chat_interface import render_chat
from ui.market_terminal import render_market_terminal
from ui.price_forecast import render_price_forecast


ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def configure_page() -> None:
    st.set_page_config(
        page_title="AI BUFFETT",
        page_icon="AB",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    apply_crt_styles(reduced_motion=st.session_state.get("reduced_motion", False))


def render_header() -> None:
    st.markdown(
        """
        <header class="ab-header">
          <div>
            <span class="ab-kicker">THE INTELLIGENT VALUE INVESTOR</span>
            <h1>AI BUFFETT</h1>
          </div>
          <div class="ab-status">
            <span class="status-dot"></span>
            LOCAL DEMO / API 不要
          </div>
        </header>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    configure_page()

    if "reduced_motion" not in st.session_state:
        st.session_state.reduced_motion = False
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "私はDr. Know。企業の本質、競争優位性、財務の安全性を一緒に考えます。"
                    "まずは、あなたが今日知りたい銘柄や投資テーマを教えてください。"
                ),
            }
        ]

    render_header()
    st.toggle(
        "低アニメーションモード",
        key="reduced_motion",
        help="走査線の動き、グリッチ、起動演出を抑えます。",
    )

    left, right = st.columns([1.08, 0.92], gap="medium")
    with left:
        st.markdown(
            f"""
            <section class="portrait-panel">
              <div class="portrait-grid"></div>
              <img class="dr-know" src="data:image/svg+xml;base64,{_svg_data_uri()}"
                   alt="オリジナルキャラクター Dr. Know">
              <div class="portrait-caption">
                <span>DR. KNOW</span>
                <small>LONG-TERM INVESTMENT ADVISOR</small>
              </div>
            </section>
            """,
            unsafe_allow_html=True,
        )

    with right:
        render_market_terminal()

    render_price_forecast()
    render_chat(DemoDrKnow(), ASSETS_DIR)


def _svg_data_uri() -> str:
    import base64

    svg_path = ASSETS_DIR / "dr_know.svg"
    svg = svg_path.read_text(encoding="utf-8")
    return base64.b64encode(svg.encode("utf-8")).decode("ascii")


if __name__ == "__main__":
    main()
