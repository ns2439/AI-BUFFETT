from ui.market_terminal import DEMO_MARKET_ROWS


def test_demo_market_rows_are_explicitly_sampled() -> None:
    assert len(DEMO_MARKET_ROWS) == 5
    assert all(len(row) == 3 for row in DEMO_MARKET_ROWS)
