"""
Simple Moving Average Crossover Strategy.

Buy when fast SMA crosses above slow SMA.
Sell when fast SMA crosses below slow SMA.
"""
from typing import List
from ..base import BaseStrategy
from ...core.models import Bar


class SMACrossStrategy(BaseStrategy):
    """
    SMA Crossover Strategy.

    Parameters:
        fast_period: Fast moving average period (default: 5)
        slow_period: Slow moving average period (default: 20)
        position_pct: Position size as percentage of cash (default: 0.9)
    """

    def __init__(
        self,
        fast_period: int = 5,
        slow_period: int = 20,
        position_pct: float = 0.9,
    ):
        super().__init__()
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.position_pct = position_pct

    def on_bar(self, bar: Bar) -> None:
        """Process each bar"""
        # Need enough history
        history = self.history(bar.symbol, self.slow_period + 1)
        if len(history) < self.slow_period:
            return

        # Calculate SMAs
        closes = [b.close for b in history]

        fast_ma = sum(closes[-self.fast_period:]) / self.fast_period
        slow_ma = sum(closes[-self.slow_period:]) / self.slow_period

        prev_fast = sum(closes[-self.fast_period - 1:-1]) / self.fast_period
        prev_slow = sum(closes[-self.slow_period - 1:-1]) / self.slow_period

        # Get current position
        position = self.get_position(bar.symbol)

        # Golden cross: fast crosses above slow
        if prev_fast <= prev_slow and fast_ma > slow_ma:
            if position.quantity == 0:
                # Buy with position_pct of cash
                cash_to_use = self.cash * self.position_pct
                shares = int(cash_to_use / bar.close / 100) * 100  # Round to board lot
                if shares > 0:
                    self.buy(bar.symbol, shares)

        # Death cross: fast crosses below slow
        elif prev_fast >= prev_slow and fast_ma < slow_ma:
            if position.quantity > 0:
                # Sell all
                self.sell(bar.symbol, position.quantity)
