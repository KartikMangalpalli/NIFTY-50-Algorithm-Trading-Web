"""Tests for merging Angel One daily candles with bundled history."""
import pandas as pd
from backend.services.market_data import get_latest_combined_daily_data


def test_live_daily_merge_keeps_history_and_appends(monkeypatch):
    import backend.services.market_data as service
    base = pd.DataFrame({
        "OPEN":[100.0], "HIGH":[105.0], "LOW":[99.0], "CLOSE":[103.0],
        "SHARES_TRADED":[1000.0], "TURNOVER_CR":[1.0],
        "PREV_CLOSE":[None], "DAILY_RETURN":[None], "LOG_RETURN":[None],
        "TRUE_RANGE":[6.0], "TYPICAL_PRICE":[102.33], "NEXT_OPEN":[None],
    }, index=pd.DatetimeIndex(["2026-01-01"]))
    monkeypatch.setattr(service, "_dataset", lambda: base)
    monkeypatch.setattr(service._angel, "get_historical_candles", lambda *args: [
        ["2026-01-02T00:00:00+05:30", 103, 108, 102, 107, 1500]
    ])
    merged, meta = get_latest_combined_daily_data()
    assert len(merged) == 2
    assert merged.index[-1] == pd.Timestamp("2026-01-02")
    assert merged.iloc[-1]["CLOSE"] == 107
    assert meta["new_candles"] == 1
    assert meta["status"] == "live_daily_candles"
