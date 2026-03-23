"""
Web UI components package
"""
from .sidebar import render_sidebar
from .metrics import render_metrics, render_extended_metrics
from .charts import render_portfolio_chart, render_kline_with_signals, render_monthly_returns
from .tables import render_trades_table, render_positions_table
from .stock_search import render_stock_selector
from .strategy_selector import render_strategy_selector

__all__ = [
    'render_sidebar',
    'render_metrics',
    'render_extended_metrics',
    'render_portfolio_chart',
    'render_kline_with_signals',
    'render_monthly_returns',
    'render_trades_table',
    'render_positions_table',
    'render_stock_selector',
    'render_strategy_selector',
]
