"""Latest strategy signal endpoint, refreshed from Angel One daily candles."""
from fastapi import APIRouter, HTTPException
from backend.integrations.angel_one import AngelOneConfigurationError
from backend.services.market_data import get_latest_combined_daily_data
from backend.services.strategy_signals import get_latest_strategy_signals

router = APIRouter(prefix="/api/strategies", tags=["Strategy Signals"])


@router.get("/signals")
def latest_strategy_signals():
    try:
        frame, metadata = get_latest_combined_daily_data()
        result = get_latest_strategy_signals(
            frame if metadata["status"] == "live_daily_candles" else None,
            metadata["source"] if metadata["status"] == "live_daily_candles" else None,
        )
        result["data_status"] = metadata["status"]
        result["data_source"] = metadata["source"]
        result["data_refresh"] = metadata
        return result
    except AngelOneConfigurationError as exc:
        # Strategy research remains available even when live credentials are absent.
        result = get_latest_strategy_signals()
        result["data_refresh"] = {"status": "historical_fallback", "reason": str(exc)}
        return result
    except Exception as exc:
        # Do not hide live provider failures; report them while preserving a usable history-only mode.
        try:
            result = get_latest_strategy_signals()
            result["data_status"] = "historical_fallback"
            result["data_refresh"] = {"status": "historical_fallback", "reason": str(exc)}
            return result
        except Exception as fallback_exc:
            raise HTTPException(status_code=500, detail=f"Could not calculate strategy signals: {fallback_exc}") from fallback_exc
