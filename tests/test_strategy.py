"""
Tests for strategy module.
"""
import pytest
from quant import BaseStrategy, Bar
from quant.core.context import Context
from datetime import datetime


class ConcreteStrategy(BaseStrategy):
    """Concrete strategy for testing"""

    def __init__(self, param1=10, param2=20):
        super().__init__()
        self.param1 = param1
        self.param2 = param2
        self.bars_received = []

    def on_bar(self, bar: Bar):
        self.bars_received.append(bar)


class TestBaseStrategy:
    """Tests for BaseStrategy"""

    def test_strategy_initialization(self):
        """Test strategy can be initialized with params"""
        strategy = ConcreteStrategy(param1=5, param2=15)

        assert strategy.param1 == 5
        assert strategy.param2 == 15

    def test_strategy_context(self):
        """Test context injection"""
        strategy = ConcreteStrategy()
        ctx = Context(initial_cash=1_000_000)
        strategy._set_context(ctx)

        assert strategy._context is ctx
        assert strategy.cash == 1_000_000

    def test_buy_sell_interface(self):
        """Test buy and sell methods"""
        strategy = ConcreteStrategy()
        ctx = Context(initial_cash=1_000_000)
        strategy._set_context(ctx)

        # Buy
        order = strategy.buy('TEST001', 100)
        assert order is not None
        assert len(ctx.pending_orders) == 1

        # Sell
        order = strategy.sell('TEST001', 100)
        assert order is not None
        assert len(ctx.pending_orders) == 2

    def test_history_access(self):
        """Test history access"""
        strategy = ConcreteStrategy()
        ctx = Context(initial_cash=1_000_000)
        strategy._set_context(ctx)

        # Add some bars to history
        for i in range(5):
            bar = Bar(
                symbol='TEST001',
                datetime=datetime(2023, 1, i + 1),
                open=100 + i,
                high=101 + i,
                low=99 + i,
                close=100 + i,
                volume=1000000
            )
            ctx.update_bar(bar)

        history = strategy.history('TEST001', 3)
        assert len(history) == 3

    def test_on_bar_called(self):
        """Test that on_bar is called"""
        strategy = ConcreteStrategy()
        ctx = Context(initial_cash=1_000_000)
        strategy._set_context(ctx)

        bar = Bar(
            symbol='TEST001',
            datetime=datetime(2023, 1, 1),
            open=100,
            high=101,
            low=99,
            close=100,
            volume=1000000
        )

        strategy.on_bar(bar)
        assert len(strategy.bars_received) == 1
