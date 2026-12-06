from ai.dr_know import DemoDrKnow


def test_empty_message() -> None:
    response = DemoDrKnow().respond("  ")
    assert "どの企業" in response


def test_per_explanation() -> None:
    response = DemoDrKnow().respond("PERについて初心者向けに教えて")
    assert "株価収益率" in response
    assert "低ければ" in response


def test_purchase_request_is_not_buy_recommendation() -> None:
    response = DemoDrKnow().respond("この銘柄を買うべきですか")
    assert "保留" in response
    assert "データ" in response


def test_demo_responder_keeps_the_shared_responder_interface() -> None:
    response = DemoDrKnow().respond(
        "PERを教えて",
        conversation_history=[{"role": "user", "content": "こんにちは"}],
        market_context="S&P 500: 5000 USD",
    )
    assert "株価収益率" in response
