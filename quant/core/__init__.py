"""
Core package for the quantitative trading platform.
"""
from .models import (
    Bar, Tick, Order, Trade, Position, Portfolio,
    OrderSide, OrderType, OrderStatus, BacktestResult
)
from .context import Context
from .engine import BacktestEngine
from .event import Event, EventType, EventEmitter

__all__ = [
    'Bar', 'Tick', 'Order', 'Trade', 'Position', 'Portfolio',
    'OrderSide', 'OrderType', 'OrderStatus', 'BacktestResult',
    'Context', 'BacktestEngine',
    'Event', 'EventType', 'EventEmitter',
]
