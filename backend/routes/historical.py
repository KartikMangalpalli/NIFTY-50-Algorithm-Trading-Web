"""Historical NIFTY 50 data endpoints."""
from datetime import date
from fastapi import APIRouter, HTTPException, Query
from backend.services.historical_data import get_dataset_summary, get_historical_prices

router = APIRouter(prefix="/api/historical", tags=["Historical Data"])


@router.get("/nifty50/summary")
def historical_summary():
    try:
        return get_dataset_summary()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Historical dataset is not available on the server.") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not read historical dataset: {exc}") from exc


@router.get("/nifty50/prices")
def historical_prices(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=500, ge=1, le=1000),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=400, detail="start_date must be on or before end_date.")
    try:
        rows = get_historical_prices(
            start_date.isoformat() if start_date else None,
            end_date.isoformat() if end_date else None,
            limit,
        )
        return {
            "symbol": "NIFTY 50",
            "count": len(rows),
            "source": "Bundled Excel dataset + Angel One SmartAPI daily candles when available",
            "prices": rows,
        }
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Historical dataset is not available on the server.") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not read historical prices: {exc}") from exc
