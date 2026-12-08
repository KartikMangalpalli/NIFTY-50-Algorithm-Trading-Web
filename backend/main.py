"""FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings
from backend.routes.market import router as market_router
from backend.routes.historical import router as historical_router
from backend.routes.strategies import router as strategies_router
from backend.routes.strategy_signals import router as strategy_signals_router

settings = get_settings()
app = FastAPI(
    title="NIFTY 50 Algo Trading Decision System API",
    version="0.1.0",
    description="Market-data and strategy decision-support API. No order execution.",
)
app.add_middleware(
    CORSMiddleware,
    # Support both Vite hostnames commonly used on local Windows setups.
    allow_origins=list(set(settings.allowed_origins + [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ])),
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)
app.include_router(market_router)
app.include_router(historical_router)
app.include_router(strategies_router)
app.include_router(strategy_signals_router)


@app.get("/api/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": "NIFTY 50 Algo Trading API"}
