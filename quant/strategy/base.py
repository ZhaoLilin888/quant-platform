"""
Base strategy class for the quantitative trading platform.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, TYPE_CHECKING
from ..core.models import Bar, Order, OrderSide, OrderType
from ..core.context import Context

if TYPE_CHECKING:
    from ..core.models import Position, Portfolio


class BaseStrategy(ABC):
    """
    Base class for all trading strategies.

    To create a custom strategy:
    1. Inherit from this class
    2. Implement the on_bar() method
    3. Optionally override on_init(), on_start(), on_end()

    Use self.buy() and self.sell() to place orders.
    Use self.history() to access historical bars.
    """

    def __init__(self):
        self._context: Optional[Context] = None

    def _set_context(self, context: Context) -> None:
        """Set the strategy context (called by engine)"""
        self._context = context

    # ==================== Lifecycle Hooks ====================

    def on_init(self) -> None:
        """
        Called when the strategy is initialized.
        Use this to set up indicators, parameters, etc.
        """
        pass

    def on_start(self) -> None:
        """
        Called when backtest starts, before the first bar.
        Use this to perform any startup logic.
        """
        pass

    def on_end(self) -> None:
        """
        Called when backtest ends, after the last bar.
        Use this to perform cleanup or final analysis.
        """
        pass

    # ==================== Abstract Methods ====================

    @abstractmethod
    def on_bar(self, bar: Bar) -> None:
        """
        Called for each bar in the backtest.
        Implement your strategy logic here.

        Args:
            bar: The current bar with OHLCV data
        """
        pass

    def on_tick(self, tick) -> None:
        """
        Called for each tick (if using tick data).
        Override this for tick-based strategies.

        Args:
            tick: The current tick data
        """
        pass

    # ==================== Trading Interface ====================

    def buy(
        self,
        symbol: str,
        quantity: int,
        limit_price: Optional[float] = None
    ) -> Optional[Order]:
        """
        Place a buy order.

        Args:
            symbol: Symbol to buy
            quantity: Number of shares
            limit_price: If set, place a limit order; otherwise market order

        Returns:
            Order object if successful, None if failed
        """
        if self._context is None:
            raise RuntimeError("Strategy context not set")

        return self._context.buy(symbol, quantity, limit_price)

    def sell(
        self,
        symbol: str,
        quantity: int,
        limit_price: Optional[float] = None
    ) -> Optional[Order]:
        """
        Place a sell order.

        Args:
            symbol: Symbol to sell
            quantity: Number of shares
            limit_price: If set, place a limit order; otherwise market order

        Returns:
            Order object if successful, None if failed
        """
        if self._context is None:
            raise RuntimeError("Strategy context not set")

        return self._context.sell(symbol, quantity, limit_price)

    def close_position(self, symbol: str) -> Optional[Order]:
        """
        Close all position for a symbol.

        Args:
            symbol: Symbol to close

        Returns:
            Order object if successful, None if no position
        """
        position = self.get_position(symbol)
        if position.quantity > 0:
            return self.sell(symbol, position.quantity)
        return None

    # ==================== Data Access ====================

    def history(self, symbol: str, length: int) -> List[Bar]:
        """
        Get historical bars for a symbol.

        Args:
            symbol: Symbol to query
            length: Number of bars to retrieve

        Returns:
            List of Bar objects (most recent last)
        """
        if self._context is None:
            raise RuntimeError("Strategy context not set")

        return self._context.get_history(symbol, length)

    @property
    def portfolio(self) -> 'Portfolio':
        """Access the current portfolio"""
        if self._context is None:
            raise RuntimeError("Strategy context not set")
        return self._context.portfolio

    @property
    def cash(self) -> float:
        """Current available cash"""
        return self.portfolio.cash

    @property
    def total_value(self) -> float:
        """Total portfolio value"""
        return self.portfolio.total_value

    def get_position(self, symbol: str) -> 'Position':
        """Get position for a symbol"""
        return self.portfolio.get_position(symbol)

    def get_open_positions(self) -> dict:
        """Get all non-empty positions"""
        return {
            s: p for s, p in self.portfolio.positions.items()
            if p.quantity > 0
        }

    # ==================== Utility Methods ====================

    @property
    def current_datetime(self):
        """Current datetime in the backtest"""
        if self._context is None:
            raise RuntimeError("Strategy context not set")
        return self._context.current_datetime

    def log(self, message: str) -> None:
        """Log a message (for debugging)"""
        print(f"[{self.current_datetime}] {message}")
