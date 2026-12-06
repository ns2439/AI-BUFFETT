from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

import streamlit as st

from ai.openai_dr_know import AIProviderError


class ChatResponder(Protocol):
    def respond(
        self,
        user_message: str,
        *,
        conversation_history: Sequence[Mapping[str, str]] | None = None,
        market_context: str | None = None,
    ) -> str:
        ...


def render_chat(
    responder: ChatResponder,
    assets_dir: Path,
    market_context: str | None = None,
) -> None:
    st.markdown('<section class="chat-panel"><h2>DR. KNOW / ADVISORY CHANNEL</h2>', unsafe_allow_html=True)

    for message in st.session_state.messages:
        with st.chat_message(message["role"], avatar="🧭" if message["role"] == "assistant" else "👤"):
            st.markdown(message["content"])

    prompt = st.chat_input("投資テーマ、銘柄、分からない用語を入力...")
    if prompt:
        conversation_history = list(st.session_state.messages)
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)

        try:
            with st.spinner("Dr. Knowが考えています..."):
                response = responder.respond(
                    prompt,
                    conversation_history=conversation_history,
                    market_context=market_context,
                )
        except AIProviderError as exc:
            st.error(str(exc))
        else:
            st.session_state.messages.append({"role": "assistant", "content": response})
            with st.chat_message("assistant", avatar="🧭"):
                st.markdown(response)

    st.markdown("</section>", unsafe_allow_html=True)
