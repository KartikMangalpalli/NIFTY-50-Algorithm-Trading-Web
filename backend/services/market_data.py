"""Market data services and safe merge of Angel One daily candles."""
from datetime import datetime, timedelta
from typing import Any
import numpy as np
import pandas as pd

from backend.integrations.angel_one import AngelOneClient
from backend.services.historical_data import _dataset

_angel = AngelOneClient()


def get_market_status_snapshot() -> dict[str, Any]:
    quote = _angel.get_nifty50_ltp()
    return {
        "symbol": "NIFTY 50", "ltp": quote.get("ltp"),
        "open": quote.get("open"), "high": quote.get("high"),
        "low": quote.get("low"), "close": quote.get("close"),
        "source": "Angel One SmartAPI",
        "retrieved_at": datetime.now().astimezone().isoformat(),
    }


def get_candles(interval: str, from_date: datetime, to_date: datetime) -> list[list[Any]]:
    return _angel.get_historical_candles(interval, from_date, to_date)


def get_latest_combined_daily_data() -> tuple[pd.DataFrame, dict[str, Any]]:
    """Append Angel One daily candles after the bundled dataset, without editing it."""
    base = _dataset().copy()
    last_date = base.index.max()
    start = last_date.to_pydatetime() + timedelta(days=1)
    end = datetime.now()
    rows = _angel.get_historical_candles("ONE_DAY", start, end)
    fallback = {
        "source": "Bundled historical Excel dataset",
        "status": "historical_fallback",
        "historical_end": last_date.date().isoformat(),
        "latest_date": last_date.date().isoformat(),
        "new_candles": 0,
    }
    if not rows:
        return base, fallback

    records: list[dict[str, float]] = []
    dates: list[pd.Timestamp] = []
    for candle in rows:
        if len(candle) < 6:
            continue
        stamp = pd.to_datetime(candle[0], errors="coerce")
        if pd.isna(stamp):
            continue
        if stamp.tzinfo is not None:
            stamp = stamp.tz_convert("Asia/Kolkata").tz_localize(None)
        stamp = stamp.normalize()
        dates.append(stamp)
        records.append({
            "OPEN": float(candle[1]), "HIGH": float(candle[2]),
            "LOW": float(candle[3]), "CLOSE": float(candle[4]),
            "SHARES_TRADED": float(candle[5] or 0), "TURNOVER_CR": 0.0,
        })
    if not records:
        return base, fallback

    live = pd.DataFrame(records, index=pd.DatetimeIndex(dates, name=base.index.name))
    live = live[~live.index.duplicated(keep="last")].sort_index()
    live = live.loc[live.index > last_date]
    if live.empty:
        return base, fallback

    columns = ["OPEN", "HIGH", "LOW", "CLOSE", "SHARES_TRADED", "TURNOVER_CR"]
    combined = pd.concat([base[columns], live[columns]])
    combined = combined[~combined.index.duplicated(keep="last")].sort_index()
    combined["PREV_CLOSE"] = combined["CLOSE"].shift(1)
    combined["DAILY_RETURN"] = combined["CLOSE"].pct_change()
    combined["LOG_RETURN"] = np.log(combined["CLOSE"] / combined["PREV_CLOSE"])
    combined["TRUE_RANGE"] = pd.concat([
        combined["HIGH"] - combined["LOW"],
        (combined["HIGH"] - combined["PREV_CLOSE"]).abs(),
        (combined["LOW"] - combined["PREV_CLOSE"]).abs(),
    ], axis=1).max(axis=1)
    combined["TYPICAL_PRICE"] = (combined["HIGH"] + combined["LOW"] + combined["CLOSE"]) / 3
    combined["NEXT_OPEN"] = combined["OPEN"].shift(-1)
    return combined, {
        "source": "Bundled Excel dataset + Angel One SmartAPI daily candles",
        "status": "live_daily_candles",
        "historical_end": last_date.date().isoformat(),
        "latest_date": combined.index.max().date().isoformat(),
        "new_candles": int(len(live)),
    }
