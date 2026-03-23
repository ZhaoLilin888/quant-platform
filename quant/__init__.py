"""
Quant Platform - A lightweight quantitative trading backtest platform.
"""
from .core import (
    BacktestEngine,
    BacktestConfig,
    Context,
    Bar,
    Order,
    Trade,
    Position,
    Portfolio,
    OrderSide,
    OrderType,
    OrderStatus,
    BacktestResult,
)
from .strategy import BaseStrategy
from .data import DataSource, TushareSource, AkshareSource, TushareProSource, UnifiedDataSource
from .analysis import BacktestReport

__version__ = '0.3.0'

__all__ = [
    # Core
    'BacktestEngine',
    'BacktestConfig',
    'Context',
    'Bar',
    'Order',
    'Trade',
    'Position',
    'Portfolio',
    'OrderSide',
    'OrderType',
    'OrderStatus',
    'BacktestResult',
    # Strategy
    'BaseStrategy',
    # Data
    'DataSource',
    'TushareSource',
    'AkshareSource',
    'TushareProSource',
    'UnifiedDataSource',
    # Analysis
    'BacktestReport',
]
