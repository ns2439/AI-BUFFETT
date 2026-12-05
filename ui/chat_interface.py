from pathlib import Path
from typing import Protocol

import streamlit as st


class ChatResponder(Protocol):
    def respond(self, user_message: str) -> str:
        ...


def render_chat(responder: ChatResponder, assets_dir: Path) -> None:
    st.markdown('<section class="chat-panel"><h2>DR. KNOW / ADVISORY CHANNEL</h2>', unsafe_allow_html=True)

    for message in st.session_state.messages:
        with st.chat_message(message["role"], avatar="🧭" if message["role"] == "assistant" else "👤"):
            st.markdown(message["content"])

    prompt = st.chat_input("投資テーマ、銘柄、分からない用語を入力...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)

        response = responder.respond(prompt)
        st.session_state.messages.append({"role": "assistant", "content": response})
        with st.chat_message("assistant", avatar="🧭"):
            st.markdown(response)

    st.markdown("</section>", unsafe_allow_html=True)
