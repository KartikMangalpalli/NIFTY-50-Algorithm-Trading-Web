"""Market data endpoints."""
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Query

from backend.integrations.angel_one import AngelOneConfigurationError
from backend.services.market_data import get_candles, get_market_status_snapshot

router = APIRouter(prefix="/api/market", tags=["Market Data"])


@router.get("/nifty50")
def nifty50_snapshot():
    try:
        return get_market_status_snapshot()
    except AngelOneConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Angel One market-data request failed: {exc}") from exc


@router.get("/nifty50/candles")
def nifty50_candles(
    interval: str = Query(default="ONE_DAY"),
    days: int = Query(default=30, ge=1, le=365),
):
    end = datetime.now()
    start = end - timedelta(days=days)
    try:
        rows = get_candles(interval, start, end)
        return {"symbol": "NIFTY 50", "interval": interval, "source": "Angel One SmartAPI", "candles": rows}
    except AngelOneConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Angel One candle request failed: {exc}") from exc
