"""
Core backtest engine for the quantitative trading platform.
"""
from typing import List, Type, Dict, Optional, Any
from datetime import date, datetime
import pandas as pd
import numpy as np
from .models import Bar, Order, Trade, BacktestResult, OrderSide, OrderStatus
from .context import Context
from ..strategy.base import BaseStrategy
from ..data.source import DataSource


class BacktestEngine:
    """
    Event-driven backtest engine.

    Features:
    - Supports multiple symbols
    - Configurable commission and slippage
    - Portfolio tracking
    - Performance metrics calculation
    """

    def __init__(
        self,
        data_source: DataSource,
        initial_cash: float = 1_000_000,
        commission: float = 0.0003,
        slippage: float = 0.0001,
    ):
        """
        Initialize backtest engine.

        Args:
            data_source: Data source for fetching market data
            initial_cash: Initial capital
            commission: Commission rate (e.g., 0.0003 = 0.03% = 万三)
            slippage: Slippage rate (e.g., 0.0001 = 0.01%)
        """
        self.data_source = data_source
        self.initial_cash = initial_cash
        self.commission = commission
        self.slippage = slippage
        self.context: Optional[Context] = None
        self.strategy: Optional[BaseStrategy] = None

    def run(
        self,
        strategy: Type[BaseStrategy],
        symbols: List[str],
        start_date: date,
        end_date: date,
        **strategy_params
    ) -> BacktestResult:
        """
        Run backtest.

        Args:
            strategy: Strategy class (not instance)
            symbols: List of symbol codes
            start_date: Backtest start date
            end_date: Backtest end date
            **strategy_params: Parameters to pass to strategy constructor

        Returns:
            BacktestResult with portfolio history, trades, and metrics
        """
        # Initialize context
        self.context = Context(
            initial_cash=self.initial_cash,
            commission=self.commission,
            slippage=self.slippage,
        )

        # Initialize strategy
        self.strategy = strategy(**strategy_params)
        self.strategy._set_context(self.context)

        # Load data
        all_bars = self._load_data(symbols, start_date, end_date)

        if all_bars.empty:
            raise ValueError("No data loaded for the specified parameters")

        # Strategy lifecycle: init
        self.strategy.on_init()

        # Strategy lifecycle: start
        self.strategy.on_start()

        # Main backtest loop
        self._run_backtest(all_bars)

        # Strategy lifecycle: end
        self.strategy.on_end()

        # Generate results
        return self._generate_result()

    def _load_data(
        self,
        symbols: List[str],
        start_date: date,
        end_date: date,
    ) -> pd.DataFrame:
        """Load data for all symbols"""
        dfs = []

        for symbol in symbols:
            try:
                df = self.data_source.get_daily(symbol, start_date, end_date)
                if df is not None and not df.empty:
                    df['symbol'] = symbol
                    dfs.append(df)
            except Exception as e:
                print(f"Warning: Failed to load data for {symbol}: {e}")

        if not dfs:
            return pd.DataFrame()

        all_data = pd.concat(dfs, ignore_index=True)
        all_data['datetime'] = pd.to_datetime(all_data['datetime'])
        all_data = all_data.sort_values(['datetime', 'symbol'])

        return all_data

    def _run_backtest(self, all_bars: pd.DataFrame) -> None:
        """Main backtest event loop"""
        # Group by datetime
        grouped = all_bars.groupby('datetime')

        for datetime, bars_df in grouped:
            # Update context datetime
            self.context.current_datetime = datetime

            # Process pending orders first (using previous close or current open)
            self._process_pending_orders(bars_df)

            # Update bar history and trigger strategy
            for _, row in bars_df.iterrows():
                bar = Bar(
                    symbol=row['symbol'],
                    datetime=datetime,
                    open=row['open'],
                    high=row['high'],
                    low=row['low'],
                    close=row['close'],
                    volume=int(row['volume']),
                    amount=row.get('amount', 0),
                )

                # Update context bar history
                self.context.update_bar(bar)

                # Trigger strategy on_bar
                self.strategy.on_bar(bar)

            # Update portfolio at end of bar
            self._update_portfolio_prices(bars_df)
            self.context.update_portfolio(datetime)

    def _process_pending_orders(self, bars_df: pd.DataFrame) -> None:
        """Process all pending orders"""
        orders_to_remove = []

        for order in self.context.pending_orders:
            # Get the bar for this symbol
            symbol_bars = bars_df[bars_df['symbol'] == order.symbol]

            if symbol_bars.empty:
                continue

            bar = symbol_bars.iloc[0]

            # Determine execution price
            if order.order_type.value == 'market':
                # Market order: execute at open price
                exec_price = bar['open']
            else:
                # Limit order: check if limit price is hit
                if order.side == OrderSide.BUY:
                    if bar['low'] <= order.limit_price:
                        exec_price = min(order.limit_price, bar['open'])
                    else:
                        continue  # Order not filled
                else:
                    if bar['high'] >= order.limit_price:
                        exec_price = max(order.limit_price, bar['open'])
                    else:
                        continue  # Order not filled

            # Execute the order
            trade = self.context.execute_order(order, exec_price)

            if trade:
                orders_to_remove.append(order)

        # Remove filled orders
        for order in orders_to_remove:
            self.context.pending_orders.remove(order)

    def _update_portfolio_prices(self, bars_df: pd.DataFrame) -> None:
        """Update current prices for all positions"""
        for symbol, position in self.context.portfolio.positions.items():
            if position.quantity > 0:
                symbol_bar = bars_df[bars_df['symbol'] == symbol]
                if not symbol_bar.empty:
                    position.update_price(symbol_bar.iloc[0]['close'])

    def _generate_result(self) -> BacktestResult:
        """Generate backtest result with metrics"""
        portfolio_df = self.context.get_portfolio_history()

        # Calculate daily returns
        if not portfolio_df.empty:
            daily_returns = portfolio_df['total_value'].pct_change().dropna()
        else:
            daily_returns = pd.Series()

        # Calculate metrics
        metrics = self._calculate_metrics(portfolio_df, daily_returns)

        return BacktestResult(
            portfolio_history=portfolio_df,
            trades=self.context.trades,
            daily_returns=daily_returns,
            **metrics
        )

    def _calculate_metrics(
        self,
        portfolio_df: pd.DataFrame,
        daily_returns: pd.Series
    ) -> Dict[str, Any]:
        """Calculate performance metrics"""
        if portfolio_df.empty:
            return {
                'total_return': 0.0,
                'annual_return': 0.0,
                'sharpe_ratio': 0.0,
                'max_drawdown': 0.0,
                'win_rate': 0.0,
                'profit_factor': 0.0,
                'total_trades': 0,
            }

        # Total return
        total_value = portfolio_df['total_value']
        total_return = (total_value.iloc[-1] / self.initial_cash) - 1

        # Annual return (assuming 252 trading days)
        days = len(portfolio_df)
        annual_return = (1 + total_return) ** (252 / max(days, 1)) - 1 if days > 0 else 0

        # Sharpe ratio (assuming risk-free rate = 3%)
        if len(daily_returns) > 1:
            excess_returns = daily_returns - 0.03 / 252
            sharpe_ratio = np.sqrt(252) * excess_returns.mean() / daily_returns.std() if daily_returns.std() > 0 else 0
        else:
            sharpe_ratio = 0

        # Maximum drawdown
        cummax = total_value.cummax()
        drawdown = (total_value - cummax) / cummax
        max_drawdown = abs(drawdown.min())

        # Trade statistics
        trades = self.context.trades
        total_trades = len(trades)

        if total_trades > 0:
            # Win rate
            winning_trades = [t for t in trades if self._is_winning_trade(t)]
            win_rate = len(winning_trades) / total_trades

            # Profit factor
            profits = []
            losses = []
            for trade in trades:
                pnl = self._calculate_trade_pnl(trade)
                if pnl >= 0:
                    profits.append(pnl)
                else:
                    losses.append(abs(pnl))

            total_profits = sum(profits)
            total_losses = sum(losses)
            profit_factor = total_profits / total_losses if total_losses > 0 else float('inf')
        else:
            win_rate = 0.0
            profit_factor = 0.0

        return {
            'total_return': total_return,
            'annual_return': annual_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'total_trades': total_trades,
        }

    def _is_winning_trade(self, trade: Trade) -> bool:
        """Determine if a trade is winning (simplified)"""
        # This is a simplified check - in reality you'd pair buy/sell trades
        position = self.context.portfolio.get_position(trade.symbol)
        if trade.side == OrderSide.SELL and position.avg_cost > 0:
            return trade.price > position.avg_cost
        return True

    def _calculate_trade_pnl(self, trade: Trade) -> float:
        """Calculate P&L for a trade (simplified)"""
        # Simplified calculation - pairs matching would be more accurate
        position = self.context.portfolio.get_position(trade.symbol)
        if trade.side == OrderSide.SELL and position.avg_cost > 0:
            return (trade.price - position.avg_cost) * trade.quantity - trade.commission
        return -trade.commission
