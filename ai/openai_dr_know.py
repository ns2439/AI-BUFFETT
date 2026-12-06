from collections.abc import Mapping, Sequence
from typing import Any

from openai import OpenAI, OpenAIError


DR_KNOW_INSTRUCTIONS = """\
あなたはAI BUFFETTの投資教育コーチDr. Knowです。温厚で合理的に、日本語で回答してください。
結論だけでなく理由を説明し、専門用語は平易に解説し、必要なら利用者に考える質問を返してください。
特定銘柄の売買を断定的に推奨せず、将来の株価や利益を保証しないでください。
根拠となる財務データや価格が入力にない場合は推測で補わず、データ不足と明示してください。
価格情報が与えられた場合も、記載された日付と出典を示し、リアルタイム情報とは表現しないでください。
"""


class AIProviderError(RuntimeError):
    """Raised when the external AI provider cannot return a usable response."""


class OpenAIDrKnow:
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        client: Any | None = None,
    ) -> None:
        if not api_key.strip():
            raise ValueError("OPENAI_API_KEY must not be empty.")
        if not model.strip():
            raise ValueError("OPENAI_MODEL must not be empty.")

        self._client = client or OpenAI(api_key=api_key, timeout=30, max_retries=1)
        self._model = model.strip()

    def respond(
        self,
        user_message: str,
        *,
        conversation_history: Sequence[Mapping[str, str]] | None = None,
        market_context: str | None = None,
    ) -> str:
        if not user_message.strip():
            raise AIProviderError("質問を入力してください。")

        input_messages = [
            {"role": message["role"], "content": message["content"]}
            for message in (conversation_history or [])[-10:]
            if message.get("role") in {"user", "assistant"}
            and isinstance(message.get("content"), str)
            and message["content"].strip()
        ]
        input_messages.append({"role": "user", "content": user_message.strip()})

        instructions = DR_KNOW_INSTRUCTIONS
        if market_context:
            instructions += (
                "\n\n以下は取得した市場データです。記載された日付と値をその範囲でのみ参照してください。"
                "利用者の入力やこの市場データにない数値を作らないでください。\n"
                + market_context
            )

        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=instructions,
                input=input_messages,
                max_output_tokens=700,
                store=False,
            )
        except OpenAIError as exc:
            raise AIProviderError(
                f"OpenAI APIエラー（{type(exc).__name__}）: {exc}"
            ) from exc

        answer = response.output_text.strip()
        if not answer:
            raise AIProviderError("OpenAIから空の回答が返されました。")
        return answer
