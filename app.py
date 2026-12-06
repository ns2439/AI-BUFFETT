import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from ai.dr_know import DemoDrKnow
from ai.openai_dr_know import OpenAIDrKnow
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


def render_header(ai_connected: bool) -> None:
    status = "OPENAI CONFIGURED" if ai_connected else "LOCAL DEMO / AI KEY REQUIRED"
    st.markdown(
        f"""
        <header class="ab-header">
          <div>
            <span class="ab-kicker">THE INTELLIGENT VALUE INVESTOR</span>
            <h1>AI BUFFETT</h1>
          </div>
          <div class="ab-status">
            <span class="status-dot"></span>{status}
          </div>
        </header>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    configure_page()
    load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    responder = OpenAIDrKnow(api_key, model) if api_key else DemoDrKnow()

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

    render_header(ai_connected=bool(api_key))
    if api_key:
        st.caption(
            f"OpenAIモデル: {model}。入力内容は回答生成のためOpenAIに送信されます。"
            "機密情報や個人情報を入力しないでください。"
        )
    else:
        st.info(
            "OpenAI APIキー未設定のため、対話はデモモードです。"
            "実AIを使うには `.env.example` を参考に `.env` を作成してください。"
        )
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
        market_context = render_market_terminal()

    render_price_forecast()
    render_chat(responder, ASSETS_DIR, market_context=market_context)


def _svg_data_uri() -> str:
    import base64

    svg_path = ASSETS_DIR / "dr_know.svg"
    svg = svg_path.read_text(encoding="utf-8")
    return base64.b64encode(svg.encode("utf-8")).decode("ascii")


if __name__ == "__main__":
    main()
