"""Tests for the bundled historical-data API service."""
from backend.services.historical_data import get_dataset_summary, get_historical_prices


def test_dataset_summary_has_expected_coverage():
    summary = get_dataset_summary()
    assert summary["symbol"] == "NIFTY 50"
    assert summary["trading_days"] == 2478
    assert summary["start_date"] == "2016-01-01"
    assert summary["end_date"] == "2026-01-01"
    assert summary["splits"]["train"]["rows"] > 0
    assert summary["splits"]["validation"]["rows"] > 0
    assert summary["splits"]["test"]["rows"] > 0


def test_historical_prices_are_chronological_and_limited():
    rows = get_historical_prices(limit=10)
    assert len(rows) == 10
    assert rows[0]["date"] < rows[-1]["date"]
    assert {"open", "high", "low", "close", "volume", "turnover_cr"} <= rows[0].keys()


def test_historical_date_filter():
    rows = get_historical_prices(start_date="2025-12-01", end_date="2025-12-31", limit=100)
    assert rows
    assert all("2025-12-01" <= row["date"] <= "2025-12-31" for row in rows)
