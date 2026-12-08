from datetime import datetime
from zoneinfo import ZoneInfo
from backend.services.market_data import get_market_session_status

IST = ZoneInfo("Asia/Kolkata")


def test_market_session_status_during_weekday_regular_hours():
    result = get_market_session_status(datetime(2026, 12, 9, 10, 0, tzinfo=IST))
    assert result["session_window"] == "REGULAR_HOURS"
    assert "holiday calendar not checked" in result["market_status_label"]


def test_market_session_status_outside_hours():
    result = get_market_session_status(datetime(2026, 12, 9, 16, 0, tzinfo=IST))
    assert result["session_window"] == "OUTSIDE_REGULAR_HOURS"


def test_market_session_status_weekend():
    result = get_market_session_status(datetime(2026, 12, 12, 11, 0, tzinfo=IST))
    assert result["session_window"] == "OUTSIDE_REGULAR_HOURS"
