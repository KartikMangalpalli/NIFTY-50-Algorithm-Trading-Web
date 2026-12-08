"""Read-only access to bundled NIFTY 50 history plus Angel One daily candles."""
from functools import lru_cache
from pathlib import Path
from typing import Any
import pandas as pd

from backend.modules.data_loader import load_data, split_data
from backend.integrations.angel_one import AngelOneConfigurationError

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "NIFTY_50_Historical_01012016_to_01012026.xlsx"


@lru_cache(maxsize=1)
def _dataset() -> pd.DataFrame:
    return load_data(DATA_FILE)


def _current_dataset() -> tuple[pd.DataFrame, dict[str, Any]]:
    try:
        from backend.services.market_data import get_latest_combined_daily_data
        return get_latest_combined_daily_data()
    except Exception as exc:
        return _dataset(), {
            "source": "Bundled historical Excel dataset",
            "status": "historical_fallback",
            "historical_end": _dataset().index.max().date().isoformat(),
            "latest_date": _dataset().index.max().date().isoformat(),
            "new_candles": 0,
            "reason": str(exc),
        }


def get_dataset_summary() -> dict[str, Any]:
    bundled = _dataset()
    df, refresh = _current_dataset()
    train, validation, test = split_data(bundled)
    original_columns = ["OPEN", "HIGH", "LOW", "CLOSE", "SHARES_TRADED", "TURNOVER_CR"]
    return {
        "symbol": "NIFTY 50",
        "source": refresh["source"],
        "data_status": refresh["status"],
        "start_date": df.index.min().date().isoformat(),
        "end_date": df.index.max().date().isoformat(),
        "trading_days": int(len(df)),
        "bundled_trading_days": int(len(bundled)),
        "new_daily_candles": int(refresh["new_candles"]),
        "columns": list(df.columns),
        "missing_values": {key: int(value) for key, value in df.isna().sum().items()},
        "source_missing_values": {key: int(df[key].isna().sum()) for key in original_columns},
        "derived_missing_values": {key: int(df[key].isna().sum()) for key in ["PREV_CLOSE", "DAILY_RETURN", "LOG_RETURN", "NEXT_OPEN"]},
        "splits": {
            "train": {"start": train.index.min().date().isoformat(), "end": train.index.max().date().isoformat(), "rows": int(len(train))},
            "validation": {"start": validation.index.min().date().isoformat(), "end": validation.index.max().date().isoformat(), "rows": int(len(validation))},
            "test": {"start": test.index.min().date().isoformat(), "end": test.index.max().date().isoformat(), "rows": int(len(test))},
        },
        "data_refresh": refresh,
    }


def get_historical_prices(
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 500,
) -> list[dict[str, Any]]:
    """Return matching OHLCV rows, including new Angel One daily candles when available."""
    df, _ = _current_dataset()
    if start_date:
        df = df.loc[pd.Timestamp(start_date):]
    if end_date:
        df = df.loc[:pd.Timestamp(end_date)]
    df = df.tail(limit)
    records = []
    for date, row in df.iterrows():
        records.append({
            "date": date.date().isoformat(),
            "open": round(float(row["OPEN"]), 2),
            "high": round(float(row["HIGH"]), 2),
            "low": round(float(row["LOW"]), 2),
            "close": round(float(row["CLOSE"]), 2),
            "volume": int(row["SHARES_TRADED"]),
            "turnover_cr": round(float(row["TURNOVER_CR"]), 2),
        })
    return records
