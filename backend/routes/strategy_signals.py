"""Read-only latest strategy signal endpoint."""
from fastapi import APIRouter, HTTPException
from backend.services.strategy_signals import get_latest_strategy_signals

router = APIRouter(prefix="/api/strategies", tags=["Strategy Signals"])


@router.get("/signals")
def latest_strategy_signals():
    try:
        return get_latest_strategy_signals()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Historical dataset is not available.") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not calculate latest strategy signals: {exc}") from exc
