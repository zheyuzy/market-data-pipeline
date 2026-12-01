import pandas as pd
import pytest

from market_data import alpaca_client


def _fake_payload():
    return {
        "bars": {
            "AAPL": [
                {"t": "2024-01-02T05:00:00Z", "o": 185.0, "h": 186.0, "l": 184.0, "c": 185.5, "v": 1000},
                {"t": "2024-01-03T05:00:00Z", "o": 185.5, "h": 187.0, "l": 185.0, "c": 186.5, "v": 1200},
            ]
        },
        "next_page_token": None,
    }


def test_get_bars_parses_payload(monkeypatch):
    monkeypatch.setattr(alpaca_client, "_request", lambda params, timeout=30: _fake_payload())
    bars = alpaca_client.get_bars("AAPL", "2024-01-01", "2024-01-10")
    assert list(bars.columns) == ["symbol", "timestamp", "open", "high", "low", "close", "volume"]
    assert len(bars) == 2
    assert bars["close"].iloc[-1] == 186.5


def test_close_panel_shape(monkeypatch):
    monkeypatch.setattr(alpaca_client, "_request", lambda params, timeout=30: _fake_payload())
    panel = alpaca_client.close_panel("AAPL", "2024-01-01", "2024-01-10")
    assert list(panel.columns) == ["AAPL"]
    assert len(panel) == 2


def test_missing_keys_raise_clear_error(monkeypatch):
    monkeypatch.delenv("ALPACA_API_KEY_ID", raising=False)
    monkeypatch.delenv("ALPACA_API_SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ALPACA_API_KEY_ID"):
        alpaca_client._headers()
