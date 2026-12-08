"""Market-data service layer."""
from datetime import datetime
from typing import Any

from backend.integrations.angel_one import AngelOneClient

_angel = AngelOneClient()


def get_market_status_snapshot() -> dict[str, Any]:
    quote = _angel.get_nifty50_ltp()
    return {
        "symbol": "NIFTY 50",
        "ltp": quote.get("ltp"),
        "open": quote.get("open"),
        "high": quote.get("high"),
        "low": quote.get("low"),
        "close": quote.get("close"),
        "source": "Angel One SmartAPI",
        "retrieved_at": datetime.now().astimezone().isoformat(),
    }


def get_candles(interval: str, from_date: datetime, to_date: datetime) -> list[list[Any]]:
    return _angel.get_historical_candles(interval, from_date, to_date)
