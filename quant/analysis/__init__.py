"""
Analysis package for the quantitative trading platform.
"""
from .metrics import (
    calculate_returns,
    calculate_cumulative_returns,
    calculate_annual_return,
    calculate_sharpe_ratio,
    calculate_max_drawdown,
    calculate_all_metrics,
)
from .report import BacktestReport

__all__ = [
    'calculate_returns',
    'calculate_cumulative_returns',
    'calculate_annual_return',
    'calculate_sharpe_ratio',
    'calculate_max_drawdown',
    'calculate_all_metrics',
    'BacktestReport',
]
