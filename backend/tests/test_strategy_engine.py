"""Tests for strategy signal generation and comparison output."""
from backend.services.strategy_engine import (
    _breakout_signal,
    _mean_reversion_signal,
    _momentum_signal,
    _trend_signal,
    run_strategy_comparison,
)
from backend.services.historical_data import _dataset


def test_all_individual_signals_are_long_flat_and_aligned():
    df = _dataset()
    signals = [
        _trend_signal(df),
        _mean_reversion_signal(df),
        _momentum_signal(df),
        _breakout_signal(df),
    ]
    for signal in signals:
        assert signal.index.equals(df.index)
        assert set(signal.unique()).issubset({0, 1})


def test_strategy_comparison_has_six_strategies_and_benchmark():
    result = run_strategy_comparison()
    assert len(result["strategies"]) == 6
    assert result["benchmark"]["final_value"] > 0
    assert len(result["equity_curve"]) == 2478
    assert result["assumptions"]["transaction_cost_bps_round_trip"] == 10
    assert result["ma_selection"]["selected_system"] in {
        "Short-term (10/30)", "Medium-term (20/50)", "Golden Cross (50/200)"
    }
    assert all("cagr_pct" in item["metrics"] for item in result["strategies"])
