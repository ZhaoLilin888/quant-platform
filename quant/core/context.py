"""
Strategy context for accessing portfolio, orders, and data during backtest.
"""
from typing import List, Dict, Optional
from datetime import datetime
from collections import defaultdict
from .models import Bar, Order, Trade, Position, Portfolio, OrderStatus


class Context:
    """
    Strategy context that provides access to portfolio, orders, and historical data.
    This is injected into strategies during backtest execution.
    """

    def __init__(
        self,
        initial_cash: float = 1_000_000,
        commission: float = 0.0003,
        slippage: float = 0.0001,
    ):
        self.initial_cash = initial_cash
        self.commission_rate = commission
        self.slippage_rate = slippage

        # Portfolio state
        self.portfolio = Portfolio(cash=initial_cash)

        # Pending orders
        self.pending_orders: List[Order] = []

        # Trade history
        self.trades: List[Trade] = []

        # Portfolio history for analysis
        self._portfolio_history: List[dict] = []

        # Bar history buffer
        self._bar_history: Dict[str, List[Bar]] = defaultdict(list)

        # Current datetime in backtest
        self.current_datetime: Optional[datetime] = None

    @property
    def cash(self) -> float:
        """Current cash"""
        return self.portfolio.cash

    @property
    def total_value(self) -> float:
        """Total portfolio value"""
        return self.portfolio.total_value

    def get_position(self, symbol: str) -> Position:
        """Get position for a symbol"""
        return self.portfolio.get_position(symbol)

    def get_history(self, symbol: str, length: int) -> List[Bar]:
        """Get historical bars for a symbol"""
        history = self._bar_history.get(symbol, [])
        return history[-length:] if length else history

    def submit_order(self, order: Order) -> None:
        """Submit an order to be processed"""
        order.create_time = self.current_datetime
        self.pending_orders.append(order)

    def buy(self, symbol: str, quantity: int, limit_price: Optional[float] = None) -> Order:
        """Convenience method to submit a buy order"""
        from .models import OrderSide, OrderType
        order = Order(
            symbol=symbol,
            side=OrderSide.BUY,
            quantity=quantity,
            order_type=OrderType.LIMIT if limit_price else OrderType.MARKET,
            limit_price=limit_price,
        )
        self.submit_order(order)
        return order

    def sell(self, symbol: str, quantity: int, limit_price: Optional[float] = None) -> Order:
        """Convenience method to submit a sell order"""
        from .models import OrderSide, OrderType
        order = Order(
            symbol=symbol,
            side=OrderSide.SELL,
            quantity=quantity,
            order_type=OrderType.LIMIT if limit_price else OrderType.MARKET,
            limit_price=limit_price,
        )
        self.submit_order(order)
        return order

    def execute_order(self, order: Order, fill_price: float) -> Trade:
        """Execute an order and return the trade"""
        from .models import OrderSide

        # Apply slippage
        if order.side == OrderSide.BUY:
            fill_price *= (1 + self.slippage_rate)
        else:
            fill_price *= (1 - self.slippage_rate)

        # Calculate amounts
        amount = fill_price * order.quantity
        commission = max(amount * self.commission_rate, 5.0)  # Minimum commission
        slippage_cost = abs(fill_price - fill_price / (1 + self.slippage_rate)) * order.quantity

        # Check if we have enough cash for buy orders
        if order.side == OrderSide.BUY:
            total_cost = amount + commission
            if total_cost > self.portfolio.cash:
                # Adjust quantity to available cash
                max_quantity = int(self.portfolio.cash / (fill_price * (1 + self.commission_rate)))
                if max_quantity < 1:
                    order.status = OrderStatus.REJECTED
                    return None
                order.quantity = max_quantity
                amount = fill_price * order.quantity
                commission = max(amount * self.commission_rate, 5.0)

        # Check if we have enough shares for sell orders
        if order.side == OrderSide.SELL:
            position = self.get_position(order.symbol)
            if order.quantity > position.quantity:
                order.quantity = position.quantity
                if order.quantity <= 0:
                    order.status = OrderStatus.REJECTED
                    return None
                amount = fill_price * order.quantity
                commission = max(amount * self.commission_rate, 5.0)

        # Update portfolio
        if order.side == OrderSide.BUY:
            self.portfolio.cash -= (amount + commission)
        else:
            self.portfolio.cash += (amount - commission)

        # Update position
        position = self.get_position(order.symbol)
        trade = Trade(
            symbol=order.symbol,
            side=order.side,
            price=fill_price,
            quantity=order.quantity,
            amount=amount,
            commission=commission,
            slippage=slippage_cost,
            trade_time=self.current_datetime,
            order_id=order.order_id,
        )
        position.update_position(trade)

        # Update order status
        order.status = OrderStatus.FILLED
        order.fill_price = fill_price
        order.fill_quantity = order.quantity
        order.fill_time = self.current_datetime

        # Record trade
        self.trades.append(trade)

        return trade

    def update_bar(self, bar: Bar) -> None:
        """Update bar history and current prices"""
        self._bar_history[bar.symbol].append(bar)
        position = self.get_position(bar.symbol)
        position.update_price(bar.close)

    def update_portfolio(self, datetime: datetime) -> None:
        """Record portfolio state"""
        self.current_datetime = datetime
        self.portfolio.datetime = datetime
        self._portfolio_history.append(self.portfolio.to_dict())

    def get_portfolio_history(self):
        """Get portfolio history as DataFrame"""
        import pandas as pd
        df = pd.DataFrame(self._portfolio_history)
        if not df.empty:
            df['datetime'] = pd.to_datetime(df['datetime'])
            df = df.set_index('datetime')
        return df
