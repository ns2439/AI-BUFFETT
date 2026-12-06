from types import SimpleNamespace

import pytest
from openai import OpenAIError

from ai.openai_dr_know import AIProviderError, OpenAIDrKnow


class FakeResponses:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.request = None

    def create(self, **kwargs):
        self.request = kwargs
        if self.error:
            raise self.error
        return self.response


class FakeClient:
    def __init__(self, responses):
        self.responses = responses


def test_openai_responder_sends_context_and_disables_response_storage() -> None:
    responses = FakeResponses(SimpleNamespace(output_text="  丁寧な回答です。  "))
    responder = OpenAIDrKnow(
        "test-key",
        model="test-model",
        client=FakeClient(responses),
    )

    answer = responder.respond(
        "PERを教えて",
        conversation_history=[{"role": "assistant", "content": "何を知りたいですか。"}],
        market_context="S&P 500: 5000 USD, 2026-12-04",
    )

    assert answer == "丁寧な回答です。"
    assert responses.request["model"] == "test-model"
    assert responses.request["store"] is False
    assert responses.request["input"][-1] == {
        "role": "user",
        "content": "PERを教えて",
    }
    assert "S&P 500" in responses.request["instructions"]


def test_openai_provider_error_is_not_converted_to_a_demo_answer() -> None:
    responses = FakeResponses(error=OpenAIError("request failed"))
    responder = OpenAIDrKnow("test-key", client=FakeClient(responses))

    with pytest.raises(AIProviderError, match="OpenAI APIエラー"):
        responder.respond("質問")


def test_openai_responder_rejects_empty_api_key() -> None:
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        OpenAIDrKnow(" ")
