"""Strategy comparison API."""
from fastapi import APIRouter, HTTPException

from backend.services.strategy_engine import run_strategy_comparison

router = APIRouter(prefix="/api/strategies", tags=["Strategy Engine"])


@router.get("/comparison")
def strategy_comparison():
    try:
        return run_strategy_comparison()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Historical dataset is not available.") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Strategy comparison failed: {exc}") from exc
