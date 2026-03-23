"""
Quant Platform - A lightweight quantitative trading backtest platform.
"""
from .core import (
    BacktestEngine,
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
from .data import DataSource, TushareSource, AkshareSource
from .analysis import BacktestReport

__version__ = '0.1.0'

__all__ = [
    # Core
    'BacktestEngine',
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
    # Analysis
    'BacktestReport',
]
