"""
Momentum Strategy.

Buy when price momentum is positive.
Sell when momentum turns negative.
"""
from typing import List
from ..base import BaseStrategy
from ...core.models import Bar


class MomentumStrategy(BaseStrategy):
    """
    Momentum Strategy based on price rate of change.

    Parameters:
        lookback: Lookback period for momentum calculation (default: 20)
        position_pct: Position size as percentage of cash (default: 0.9)
    """

    def __init__(
        self,
        lookback: int = 20,
        position_pct: float = 0.9,
    ):
        super().__init__()
        self.lookback = lookback
        self.position_pct = position_pct

    def on_bar(self, bar: Bar) -> None:
        """Process each bar"""
        history = self.history(bar.symbol, self.lookback + 1)
        if len(history) < self.lookback + 1:
            return

        closes = [b.close for b in history]

        # Calculate momentum (rate of change)
        current_price = closes[-1]
        past_price = closes[0]
        momentum = (current_price - past_price) / past_price

        # Calculate previous momentum
        prev_price = closes[-2]
        prev_past_price = closes[1] if len(closes) > 2 else past_price
        prev_momentum = (prev_price - prev_past_price) / prev_past_price

        position = self.get_position(bar.symbol)

        # Buy signal: momentum turns positive
        if prev_momentum <= 0 and momentum > 0:
            if position.quantity == 0:
                cash_to_use = self.cash * self.position_pct
                shares = int(cash_to_use / bar.close / 100) * 100
                if shares > 0:
                    self.buy(bar.symbol, shares)

        # Sell signal: momentum turns negative
        elif prev_momentum >= 0 and momentum < 0:
            if position.quantity > 0:
                self.sell(bar.symbol, position.quantity)
