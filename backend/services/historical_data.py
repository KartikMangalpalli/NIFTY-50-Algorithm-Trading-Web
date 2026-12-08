"""Read-only access to the bundled NIFTY 50 historical dataset."""
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from backend.modules.data_loader import load_data, split_data

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "NIFTY_50_Historical_01012016_to_01012026.xlsx"


@lru_cache(maxsize=1)
def _dataset() -> pd.DataFrame:
    """Load and preprocess the bundled workbook once per API process."""
    return load_data(DATA_FILE)


def get_dataset_summary() -> dict[str, Any]:
    df = _dataset()
    train, validation, test = split_data(df)
    return {
        "symbol": "NIFTY 50",
        "source": "Bundled historical Excel dataset",
        "start_date": df.index.min().date().isoformat(),
        "end_date": df.index.max().date().isoformat(),
        "trading_days": int(len(df)),
        "columns": list(df.columns),
        "missing_values": {key: int(value) for key, value in df.isna().sum().items()},
        "source_missing_values": {key: int(df[key].isna().sum()) for key in ["OPEN", "HIGH", "LOW", "CLOSE", "SHARES_TRADED", "TURNOVER_CR"]},
        "derived_missing_values": {key: int(df[key].isna().sum()) for key in ["PREV_CLOSE", "DAILY_RETURN", "LOG_RETURN", "NEXT_OPEN"]},
        "splits": {
            "train": {"start": train.index.min().date().isoformat(), "end": train.index.max().date().isoformat(), "rows": int(len(train))},
            "validation": {"start": validation.index.min().date().isoformat(), "end": validation.index.max().date().isoformat(), "rows": int(len(validation))},
            "test": {"start": test.index.min().date().isoformat(), "end": test.index.max().date().isoformat(), "rows": int(len(test))},
        },
    }


def get_historical_prices(
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 500,
) -> list[dict[str, Any]]:
    """Return the most recent matching OHLCV rows, in chronological order."""
    df = _dataset()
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
