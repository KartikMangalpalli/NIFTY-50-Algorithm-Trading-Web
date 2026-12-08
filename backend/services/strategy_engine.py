"""Strategy signal generation and backtesting for all six Part 1 systems.

Signals follow the source notebooks and are generated at the daily close.
The shared Backtester executes them at the next trading day's open.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np
import pandas as pd

from backend.modules.backtester import Backtester, compute_metrics
from backend.modules.indicators import (
    adx, atr, bollinger_bands, donchian_channel, ema, historical_volatility,
    macd, rsi, sma, roc, zscore,
)
from backend.services.historical_data import _dataset

INITIAL_CAPITAL = 100_000.0
COST_BPS = 10.0
RISK_FREE_RATE = 0.065
TRAIN_END = "2021-12-31"
VALIDATION_END = "2023-06-30"

REGIME_BULL = "Bull Trend"
REGIME_BEAR = "Bear/Volatile"
REGIME_MEAN_REV = "Mean-Reverting"
REGIME_HIGH_VOL = "High Volatility"
REGIME_TRANS = "Transitional"


def _stateful_signal(index: pd.Index, entry: pd.Series, exit_: pd.Series) -> pd.Series:
    """Convert entry/exit conditions into a persistent long/flat signal."""
    result = pd.Series(0, index=index, dtype=int)
    active = False
    for i, date in enumerate(index):
        if not active and bool(entry.iloc[i]):
            active = True
        elif active and bool(exit_.iloc[i]):
            active = False
        result.iloc[i] = int(active)
    return result


def _trend_signal(df: pd.DataFrame) -> pd.Series:
    close = df["CLOSE"]
    momentum = roc(close, 252)
    trend = sma(close, 200)
    strength = adx(df["HIGH"], df["LOW"], close, 14)["adx"]
    entry = (momentum > 0) & (close > trend) & (strength > 20)
    exit_ = (momentum < 0) | (close < trend) | (strength < 15)
    return _stateful_signal(df.index, entry, exit_)


def _mean_reversion_signal(df: pd.DataFrame) -> pd.Series:
    close = df["CLOSE"]
    z = zscore(close, 20)
    r = rsi(close, 14)
    trend = sma(close, 200)
    signal = pd.Series(0, index=df.index, dtype=int)
    active, held = False, 0
    for i in range(len(df)):
        if pd.isna(z.iloc[i]) or pd.isna(r.iloc[i]) or pd.isna(trend.iloc[i]):
            signal.iloc[i] = 0
            continue
        if not active:
            if z.iloc[i] < -1.5 and r.iloc[i] < 35 and close.iloc[i] > trend.iloc[i]:
                active, held = True, 0
        else:
            held += 1
            if z.iloc[i] > 0.0 or r.iloc[i] > 60 or held >= 10:
                active, held = False, 0
        signal.iloc[i] = int(active)
    return signal


def _momentum_signal(df: pd.DataFrame) -> pd.Series:
    close = df["CLOSE"]
    components = [roc(close, p) for p in (20, 60, 120, 252)]
    composite = sum(w * value for w, value in zip((0.10, 0.20, 0.30, 0.40), components))
    composite_z = zscore(composite, 252)
    macd_data = macd(close, 12, 26, 9)
    absolute_momentum = components[-1]
    entry = (
        (composite_z > 0.0)
        & (macd_data["macd_line"] > macd_data["signal_line"])
        & (absolute_momentum > 0)
    )
    exit_ = (
        (composite_z < -0.5)
        | (macd_data["macd_line"] < macd_data["signal_line"])
        | (absolute_momentum < 0)
    )
    return _stateful_signal(df.index, entry, exit_)


def _breakout_signal(df: pd.DataFrame) -> pd.Series:
    close, high, low = df["CLOSE"], df["HIGH"], df["LOW"]
    volume = df["SHARES_TRADED"]
    entry_channel = donchian_channel(high, low, 20)
    exit_channel = donchian_channel(high, low, 10)
    atr_values = atr(high, low, close, 14)
    volume_average = sma(volume.astype(float), 20)
    strength = adx(high, low, close, 14)["adx"]
    previous_upper = entry_channel["upper"].shift(1)
    previous_exit_lower = exit_channel["lower"].shift(1)
    signal = pd.Series(0, index=df.index, dtype=int)
    active, held, entry_price, atr_at_entry = False, 0, None, None
    for i in range(len(df)):
        if pd.isna(previous_upper.iloc[i]) or pd.isna(atr_values.iloc[i]):
            signal.iloc[i] = 0
            continue
        price = close.iloc[i]
        if not active:
            if (
                price > previous_upper.iloc[i]
                and not pd.isna(volume_average.iloc[i])
                and volume.iloc[i] > volume_average.iloc[i]
                and not pd.isna(strength.iloc[i])
                and strength.iloc[i] > 20
            ):
                active, entry_price, atr_at_entry, held = True, price, atr_values.iloc[i], 0
        else:
            held += 1
            stop = entry_price - 2.0 * atr_at_entry
            channel_exit = (
                price < previous_exit_lower.iloc[i]
                if not pd.isna(previous_exit_lower.iloc[i]) else False
            )
            if channel_exit or price < stop or held >= 60:
                active, entry_price, atr_at_entry, held = False, None, None, 0
        signal.iloc[i] = int(active)
    return signal


def _ma_signal(fast_ma: pd.Series, slow_ma: pd.Series, histogram: pd.Series) -> pd.Series:
    entry = (fast_ma > slow_ma) & (histogram > 0)
    exit_ = (fast_ma <= slow_ma) | (histogram < 0)
    return _stateful_signal(fast_ma.index, entry, exit_)


def _regimes(df: pd.DataFrame) -> tuple[pd.Series, dict[str, float]]:
    close = df["CLOSE"]
    sma200 = sma(close, 200)
    strength = adx(df["HIGH"], df["LOW"], close, 14)["adx"]
    volatility = historical_volatility(close, 21)
    train = df.loc[:TRAIN_END].index
    train_adx = strength.reindex(train).dropna()
    train_hv = volatility.reindex(train).dropna()
    if train_adx.empty or train_hv.empty:
        raise ValueError("Insufficient training observations to calculate regime thresholds.")
    thresholds = {
        "adx_trend": float(train_adx.quantile(0.60)),
        "adx_range": float(train_adx.quantile(0.40)),
        "hv_high": float(train_hv.quantile(0.70)),
        "hv_median": float(train_hv.quantile(0.50)),
    }
    raw = pd.Series(REGIME_TRANS, index=df.index, dtype=object)
    for i in range(len(df)):
        adx_value, hv, price, average = (
            strength.iloc[i], volatility.iloc[i], close.iloc[i], sma200.iloc[i]
        )
        if pd.isna(adx_value) or pd.isna(hv) or pd.isna(average):
            continue
        trending = adx_value > thresholds["adx_trend"]
        ranging = adx_value < thresholds["adx_range"]
        high_vol = hv > thresholds["hv_high"]
        low_vol = hv < thresholds["hv_median"]
        above_average = price > average
        if high_vol and not (trending and above_average):
            raw.iloc[i] = REGIME_HIGH_VOL
        elif trending and above_average and not high_vol:
            raw.iloc[i] = REGIME_BULL
        elif trending and not above_average:
            raw.iloc[i] = REGIME_BEAR
        elif ranging and low_vol:
            raw.iloc[i] = REGIME_MEAN_REV
        else:
            raw.iloc[i] = REGIME_TRANS

    # Match the notebook's five-consecutive-day persistence filter.
    stable = raw.copy()
    current = raw.iloc[0]
    pending, pending_count = current, 0
    for i, candidate in enumerate(raw):
        if candidate == current:
            pending, pending_count = candidate, 0
        else:
            if candidate == pending:
                pending_count += 1
            else:
                pending, pending_count = candidate, 1
            if pending_count >= 5:
                current, pending_count = pending, 0
        stable.iloc[i] = current
    return stable, thresholds


def _adaptive_signal(
    regimes: pd.Series,
    trend: pd.Series,
    mean_reversion: pd.Series,
    ma: pd.Series,
    breakout: pd.Series,
    momentum: pd.Series,
) -> pd.Series:
    signal = pd.Series(0, index=regimes.index, dtype=int)
    for date, regime in regimes.items():
        if regime == REGIME_BULL:
            signal.loc[date] = int(0.6 * trend.loc[date] + 0.4 * ma.loc[date] >= 0.3)
        elif regime == REGIME_MEAN_REV:
            signal.loc[date] = int(mean_reversion.loc[date])
        elif regime == REGIME_HIGH_VOL:
            signal.loc[date] = int(breakout.loc[date])
        elif regime == REGIME_BEAR:
            signal.loc[date] = 0
        else:
            signal.loc[date] = int(momentum.loc[date])
    return signal


def _safe_number(value: Any) -> Any:
    if isinstance(value, (np.floating, float)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, (np.integer,)):
        return int(value)
    return value


def _metrics_for(df: pd.DataFrame, signal: pd.Series) -> dict[str, Any]:
    result = Backtester(df, initial_capital=INITIAL_CAPITAL, cost_bps=COST_BPS).run(signal)
    metrics = dict(result.metrics)
    metrics["final_value"] = round(float(result.portfolio_val.iloc[-1]), 2)
    metrics["exposure_pct"] = round(float(result.position.mean() * 100), 2)
    metrics["entries"] = int(signal.diff().clip(lower=0).sum())
    metrics["completed_trades"] = int(len(result.trade_log))
    return {key: _safe_number(value) for key, value in metrics.items()}


@lru_cache(maxsize=1)
def run_strategy_comparison() -> dict[str, Any]:
    """Run six strategies and benchmark over the bundled historical dataset."""
    df = _dataset()
    close = df["CLOSE"]
    trend_signal = _trend_signal(df)
    mean_signal = _mean_reversion_signal(df)
    momentum_signal = _momentum_signal(df)
    breakout_signal = _breakout_signal(df)

    macd_data = macd(close, 12, 26, 9)
    ma_systems = {
        "Short-term (10/30)": (10, 30),
        "Medium-term (20/50)": (20, 50),
        "Golden Cross (50/200)": (50, 200),
    }
    validation = df.loc[pd.Timestamp(TRAIN_END) + pd.Timedelta(days=1):VALIDATION_END]
    ma_candidates: dict[str, tuple[pd.Series, dict[str, Any]]] = {}
    for name, (fast_period, slow_period) in ma_systems.items():
        signal = _ma_signal(ema(close, fast_period), ema(close, slow_period), macd_data["histogram"])
        full_result = Backtester(df, INITIAL_CAPITAL, COST_BPS).run(signal)
        val_returns = full_result.returns.reindex(validation.index).dropna()
        val_equity = full_result.portfolio_val.reindex(validation.index)
        if val_returns.empty or val_equity.dropna().empty:
            continue
        val_metrics = compute_metrics(
            val_returns, val_equity, float(val_equity.dropna().iloc[0]),
            risk_free_rate=RISK_FREE_RATE, benchmark_close=validation["CLOSE"],
        )
        ma_candidates[name] = (signal, val_metrics)
    if not ma_candidates:
        raise ValueError("Could not evaluate moving-average systems on the validation period.")
    best_ma_name = max(
        ma_candidates,
        key=lambda name: ma_candidates[name][1].get("sharpe_ratio", -np.inf)
        if ma_candidates[name][1].get("sharpe_ratio") is not None else -np.inf,
    )
    ma_signal = ma_candidates[best_ma_name][0]

    # The adaptive-selection notebook uses its own fixed EMA(20/50) + MACD
    # signal for regime routing, independent of the validation-selected MA system.
    adaptive_ma_signal = _ma_signal(ema(close, 20), ema(close, 50), macd_data["histogram"])
    regimes, thresholds = _regimes(df)
    adaptive_signal = _adaptive_signal(
        regimes, trend_signal, mean_signal, adaptive_ma_signal, breakout_signal, momentum_signal
    )
    signals = {
        "Trend Following Momentum": trend_signal,
        "Mean Reversion": mean_signal,
        "Multi-Factor Momentum": momentum_signal,
        "Breakout": breakout_signal,
        "MA Crossover": ma_signal,
        "Adaptive Strategy Selection": adaptive_signal,
    }

    strategy_results = []
    for name, signal in signals.items():
        metrics = _metrics_for(df, signal)
        strategy_results.append({
            "name": name,
            "metrics": metrics,
            "selected_ma_system": best_ma_name if name == "MA Crossover" else None,
        })

    benchmark_returns = close.pct_change().fillna(0)
    benchmark_equity = INITIAL_CAPITAL * (1 + benchmark_returns).cumprod()
    benchmark_metrics = compute_metrics(
        benchmark_returns, benchmark_equity, INITIAL_CAPITAL,
        risk_free_rate=RISK_FREE_RATE,
    )
    benchmark_payload = {
        key: _safe_number(value) for key, value in benchmark_metrics.items()
    }
    benchmark_payload["final_value"] = round(float(benchmark_equity.iloc[-1]), 2)
    benchmark_payload["exposure_pct"] = 100.0

    # Compact chart payload: all dates are retained for a clear equity curve.
    chart = [{"date": date.date().isoformat()} for date in df.index]
    equity_series = {}
    for name, signal in signals.items():
        result = Backtester(df, INITIAL_CAPITAL, COST_BPS).run(signal)
        equity_series[name] = result.portfolio_val
    for i, item in enumerate(chart):
        for name, series in equity_series.items():
            item[name] = round(float(series.iloc[i]), 2)
        item["NIFTY 50 Buy & Hold"] = round(float(benchmark_equity.iloc[i]), 2)

    regime_counts = regimes.value_counts()
    return {
        "symbol": "NIFTY 50",
        "period": {"start": df.index.min().date().isoformat(), "end": df.index.max().date().isoformat()},
        "assumptions": {
            "initial_capital": INITIAL_CAPITAL,
            "transaction_cost_bps_round_trip": COST_BPS,
            "execution": "Signal at close; execution at next trading-day open",
            "direction": "Long-only",
            "risk_free_rate_pct": RISK_FREE_RATE * 100,
            "benchmark": "NIFTY 50 Buy & Hold",
            "validation_period": {"start": validation.index.min().date().isoformat(), "end": validation.index.max().date().isoformat()},
        },
        "ma_selection": {
            "selected_system": best_ma_name,
            "selection_method": "Highest Sharpe ratio on validation period",
            "validation_metrics": {
                name: {key: _safe_number(value) for key, value in metrics.items()}
                for name, (_, metrics) in ma_candidates.items()
            },
        },
        "regime_thresholds": thresholds,
        "regime_distribution": {str(key): int(value) for key, value in regime_counts.items()},
        "strategies": strategy_results,
        "benchmark": benchmark_payload,
        "equity_curve": chart,
        "disclaimer": "Historical backtest results only; not a prediction or investment recommendation.",
    }
