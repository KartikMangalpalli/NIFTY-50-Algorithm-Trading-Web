"""Tests for latest daily-close strategy signal output."""
from backend.services.strategy_signals import get_latest_strategy_signals


def test_latest_signals_cover_all_six_systems():
    result = get_latest_strategy_signals()
    assert len(result["signals"]) == 6
    assert result["data_status"] == "historical_only"
    assert result["calculated_at"] == "2026-01-01"
    assert all(item["signal"] in {"BUY", "SELL", "HOLD"} for item in result["signals"])
    assert all(item["position"] in {"LONG", "FLAT"} for item in result["signals"])
    assert all(item["indicators"] for item in result["signals"])
