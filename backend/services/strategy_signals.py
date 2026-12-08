"""Latest strategy states calculated on the freshest available daily candles."""
from typing import Any
import numpy as np
import pandas as pd

from backend.modules.indicators import adx, atr, donchian_channel, ema, macd, historical_volatility, rsi, sma, roc, zscore
from backend.services.historical_data import _dataset
from backend.services.strategy_engine import (
    _trend_signal, _mean_reversion_signal, _momentum_signal, _breakout_signal,
    _ma_signal, _regimes, _adaptive_signal, run_strategy_comparison,
)

MA_PERIODS = {
    "Short-term (10/30)": (10, 30),
    "Medium-term (20/50)": (20, 50),
    "Golden Cross (50/200)": (50, 200),
}


def _number(value: Any, digits: int = 3):
    if value is None or pd.isna(value) or not np.isfinite(float(value)):
        return None
    return round(float(value), digits)


def _state(signal: pd.Series) -> tuple[str, int]:
    current = int(signal.iloc[-1])
    previous = int(signal.iloc[-2]) if len(signal) > 1 else 0
    if current and not previous:
        return "BUY", current
    if not current and previous:
        return "SELL", current
    return "HOLD", current


def get_latest_strategy_signals(df: pd.DataFrame | None = None, data_source: str | None = None) -> dict[str, Any]:
    # Use the complete history plus any newly fetched Angel One daily candles.
    df = (df if df is not None else _dataset()).copy()
    if len(df) < 300:
        raise ValueError("At least 300 daily observations are required to calculate the strategy indicators.")
    close, high, low = df["CLOSE"], df["HIGH"], df["LOW"]
    volume = df["SHARES_TRADED"].astype(float)
    latest_date = df.index[-1]
    comparison = run_strategy_comparison()
    trend = _trend_signal(df)
    mean_rev = _mean_reversion_signal(df)
    momentum = _momentum_signal(df)
    breakout = _breakout_signal(df)

    ma_name = comparison["ma_selection"]["selected_system"]
    fast_period, slow_period = MA_PERIODS[ma_name]
    macd_data = macd(close, 12, 26, 9)
    ma_signal = _ma_signal(ema(close, fast_period), ema(close, slow_period), macd_data["histogram"])
    adaptive_ma = _ma_signal(ema(close, 20), ema(close, 50), macd_data["histogram"])
    regimes, thresholds = _regimes(df)

    rsi_values = rsi(close, 14)
    adx_values = adx(high, low, close, 14)
    atr_values = atr(high, low, close, 14)
    sma200 = sma(close, 200)
    roc_12m = roc(close, 252)
    composite = sum(w * roc(close, p) for w, p in zip((0.10, 0.20, 0.30, 0.40), (20, 60, 120, 252)))
    composite_z = zscore(composite, 252)
    volume_sma = sma(volume, 20)
    donchian20 = donchian_channel(high, low, 20)
    donchian10 = donchian_channel(high, low, 10)
    hv = historical_volatility(close, 21)
    date_label = latest_date.date().isoformat()
    price = float(close.iloc[-1])
    latest_regime = str(regimes.iloc[-1])

    strategy_specs = [
        ("Trend Following Momentum", trend, {
            "12M momentum": f"{_number(roc_12m.iloc[-1] * 100, 2)}%",
            "Close vs SMA 200": "Above" if price > sma200.iloc[-1] else "Below",
            "ADX (14)": _number(adx_values["adx"].iloc[-1], 2),
        }, "12-month momentum, SMA(200) trend filter and ADX strength filter."),
        ("Mean Reversion", mean_rev, {
            "Bollinger z-score (20)": _number(zscore(close, 20).iloc[-1], 2),
            "RSI (14)": _number(rsi_values.iloc[-1], 2),
            "SMA 200": _number(sma200.iloc[-1], 2),
        }, "Bollinger z-score and RSI oversold entry with trend and time-based exits."),
        ("Multi-Factor Momentum", momentum, {
            "Composite momentum z-score": _number(composite_z.iloc[-1], 2),
            "MACD histogram": _number(macd_data["histogram"].iloc[-1], 2),
            "12M momentum": f"{_number(roc_12m.iloc[-1] * 100, 2)}%",
        }, "Weighted 1M, 3M, 6M and 12M momentum confirmed by MACD."),
        ("Breakout", breakout, {
            "20-day Donchian upper": _number(donchian20["upper"].shift(1).iloc[-1], 2),
            "Volume vs 20-day average": "Above" if volume.iloc[-1] > volume_sma.iloc[-1] else "Below",
            "ATR (14)": _number(atr_values.iloc[-1], 2),
            "10-day exit channel": _number(donchian10["lower"].shift(1).iloc[-1], 2),
        }, "20-day Donchian breakout with volume and ADX confirmation; ATR stop and channel/time exits."),
        ("MA Crossover", ma_signal, {
            "Selected MA system": ma_name,
            f"EMA ({fast_period})": _number(ema(close, fast_period).iloc[-1], 2),
            f"EMA ({slow_period})": _number(ema(close, slow_period).iloc[-1], 2),
            "MACD histogram": _number(macd_data["histogram"].iloc[-1], 2),
        }, "EMA crossover with MACD histogram confirmation; MA system selected by validation Sharpe."),
        ("Adaptive Strategy Selection", _adaptive_signal(regimes, trend, mean_rev, adaptive_ma, breakout, momentum), {
            "Market regime": latest_regime,
            "ADX (14)": _number(adx_values["adx"].iloc[-1], 2),
            "Historical volatility (21d)": _number(hv.iloc[-1] * 100, 2),
            "Regime ADX trend threshold": _number(thresholds["adx_trend"], 2),
            "Regime high-volatility threshold": _number(thresholds["hv_high"] * 100, 2),
        }, "Routes to trend/MA, mean-reversion, breakout or momentum according to the classified regime."),
    ]

    results = []
    for name, series, indicators, description in strategy_specs:
        action, active = _state(series)
        results.append({
            "name": name, "signal": action, "position": "LONG" if active else "FLAT",
            "calculated_at": date_label, "indicators": indicators, "method": description,
        })

    return {
        "symbol": "NIFTY 50", "calculated_at": date_label,
        "latest_close": round(price, 2),
        "data_source": data_source or "Bundled historical Excel dataset",
        "data_status": "live_daily_candles" if data_source else "historical_only",
        "market_regime": latest_regime,
        "ma_system_selected_on_validation": ma_name, "signals": results,
        "disclaimer": (
            "Signals are calculated at the latest available daily close. "
            "They are research states, not intraday signals, investment advice, or order instructions."
        ),
    }
