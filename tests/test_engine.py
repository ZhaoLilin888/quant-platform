"""
Tests for backtest engine.
"""
import pytest
from datetime import date
import pandas as pd
import numpy as np

from quant import BacktestEngine, BaseStrategy, Bar, OrderSide
from quant.data import DataSource


class MockDataSource(DataSource):
    """Mock data source for testing"""

    def get_daily(self, symbol: str, start_date: date, end_date: date) -> pd.DataFrame:
        """Generate mock daily data"""
        dates = pd.date_range(start_date, end_date, freq='B')  # Business days

        # Generate random walk prices
        np.random.seed(42)
        returns = np.random.randn(len(dates)) * 0.02
        prices = 100 * np.exp(np.cumsum(returns))

        df = pd.DataFrame({
            'datetime': dates,
            'open': prices * (1 + np.random.randn(len(dates)) * 0.005),
            'high': prices * (1 + np.abs(np.random.randn(len(dates))) * 0.01),
            'low': prices * (1 - np.abs(np.random.randn(len(dates))) * 0.01),
            'close': prices,
            'volume': np.random.randint(1000000, 10000000, len(dates)),
            'amount': prices * np.random.randint(1000000, 10000000, len(dates)),
        })

        return df

    def get_symbols(self):
        return ['MOCK001']


class TestBacktestEngine:
    """Tests for BacktestEngine"""

    def test_engine_initialization(self):
        """Test engine initializes correctly"""
        engine = BacktestEngine(
            data_source=MockDataSource(),
            initial_cash=1_000_000,
            commission=0.0003,
        )

        assert engine.initial_cash == 1_000_000
        assert engine.commission == 0.0003

    def test_simple_strategy(self):
        """Test running a simple strategy"""
        class SimpleStrategy(BaseStrategy):
            def on_bar(self, bar: Bar):
                pass

        engine = BacktestEngine(
            data_source=MockDataSource(),
            initial_cash=1_000_000,
        )

        result = engine.run(
            strategy=SimpleStrategy,
            symbols=['MOCK001'],
            start_date=date(2023, 1, 1),
            end_date=date(2023, 3, 31),
        )

        # Should have portfolio history
        assert not result.portfolio_history.empty
        assert result.total_value == 1_000_000  # No trades, same value

    def test_buy_and_hold_strategy(self):
        """Test a buy and hold strategy"""
        class BuyAndHold(BaseStrategy):
            def on_init(self):
                self.bought = False

            def on_bar(self, bar: Bar):
                if not self.bought:
                    shares = int(self.cash * 0.9 / bar.close / 100) * 100
                    if shares > 0:
                        self.buy(bar.symbol, shares)
                        self.bought = True

        engine = BacktestEngine(
            data_source=MockDataSource(),
            initial_cash=1_000_000,
        )

        result = engine.run(
            strategy=BuyAndHold,
            symbols=['MOCK001'],
            start_date=date(2023, 1, 1),
            end_date=date(2023, 3, 31),
        )

        # Should have executed trades
        assert len(result.trades) > 0
        # Portfolio value should have changed
        assert result.total_value != 1_000_000


class TestContext:
    """Tests for strategy context"""

    def test_buy_order(self):
        """Test buy order submission"""
        from quant.core.context import Context

        ctx = Context(initial_cash=1_000_000)
        order = ctx.buy('TEST001', 100)

        assert order.symbol == 'TEST001'
        assert order.quantity == 100
        assert order.side == OrderSide.BUY
        assert len(ctx.pending_orders) == 1


class TestModels:
    """Tests for data models"""

    def test_position_pnl(self):
        """Test position P&L calculation"""
        from quant import Position

        pos = Position(symbol='TEST001', quantity=1000, avg_cost=10.0, current_price=12.0)

        assert pos.market_value == 12000
        assert pos.profit_loss == 2000
        assert pos.profit_loss_pct == 0.2

    def test_portfolio_value(self):
        """Test portfolio total value"""
        from quant import Portfolio, Position

        portfolio = Portfolio(cash=50000)
        portfolio.positions['TEST001'] = Position(
            symbol='TEST001',
            quantity=1000,
            avg_cost=10.0,
            current_price=15.0
        )

        assert portfolio.positions_value == 15000
        assert portfolio.total_value == 65000
