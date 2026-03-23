"""
Core data models for the quantitative trading platform.
"""
from dataclasses import dataclass, field
from datetime import datetime, date
from enum import Enum
from typing import Optional, List
import pandas as pd


class OrderSide(Enum):
    """Order direction"""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """Order type"""
    MARKET = "market"
    LIMIT = "limit"


class OrderStatus(Enum):
    """Order status"""
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class Bar:
    """OHLCV bar data"""
    symbol: str
    datetime: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    amount: float = 0.0

    def to_dict(self) -> dict:
        return {
            'symbol': self.symbol,
            'datetime': self.datetime,
            'open': self.open,
            'high': self.high,
            'low': self.low,
            'close': self.close,
            'volume': self.volume,
            'amount': self.amount,
        }


@dataclass
class Tick:
    """Tick data"""
    symbol: str
    datetime: datetime
    price: float
    volume: int
    bid: float = 0.0
    ask: float = 0.0


@dataclass
class Order:
    """Order representation"""
    symbol: str
    side: OrderSide
    quantity: int
    order_type: OrderType = OrderType.MARKET
    limit_price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    create_time: Optional[datetime] = None
    fill_time: Optional[datetime] = None
    fill_price: Optional[float] = None
    fill_quantity: int = 0
    order_id: Optional[str] = None

    def __post_init__(self):
        if self.create_time is None:
            self.create_time = datetime.now()
        if self.order_id is None:
            self.order_id = f"{self.symbol}_{self.create_time.timestamp()}"


@dataclass
class Trade:
    """Trade record"""
    symbol: str
    side: OrderSide
    price: float
    quantity: int
    amount: float
    commission: float
    slippage: float
    trade_time: datetime
    order_id: str

    @property
    def net_amount(self) -> float:
        """Net amount after costs"""
        if self.side == OrderSide.BUY:
            return -(self.amount + self.commission)
        else:
            return self.amount - self.commission


@dataclass
class Position:
    """Position for a single symbol"""
    symbol: str
    quantity: int = 0
    avg_cost: float = 0.0
    current_price: float = 0.0

    @property
    def market_value(self) -> float:
        """Current market value"""
        return self.quantity * self.current_price

    @property
    def profit_loss(self) -> float:
        """Unrealized P&L"""
        if self.quantity == 0 or self.avg_cost == 0:
            return 0.0
        return (self.current_price - self.avg_cost) * self.quantity

    @property
    def profit_loss_pct(self) -> float:
        """Unrealized P&L percentage"""
        if self.avg_cost == 0:
            return 0.0
        return (self.current_price - self.avg_cost) / self.avg_cost

    def update_position(self, trade: Trade) -> None:
        """Update position after a trade"""
        if trade.side == OrderSide.BUY:
            new_cost = self.avg_cost * self.quantity + trade.price * trade.quantity
            self.quantity += trade.quantity
            self.avg_cost = new_cost / self.quantity if self.quantity > 0 else 0
        else:
            self.quantity -= trade.quantity
            if self.quantity <= 0:
                self.quantity = 0
                self.avg_cost = 0

    def update_price(self, price: float) -> None:
        """Update current market price"""
        self.current_price = price


@dataclass
class Portfolio:
    """Portfolio state"""
    cash: float
    positions: dict = field(default_factory=dict)
    datetime: Optional[datetime] = None

    @property
    def total_value(self) -> float:
        """Total portfolio value"""
        return self.cash + sum(p.market_value for p in self.positions.values())

    @property
    def positions_value(self) -> float:
        """Total positions market value"""
        return sum(p.market_value for p in self.positions.values())

    @property
    def positions_profit_loss(self) -> float:
        """Total unrealized P&L"""
        return sum(p.profit_loss for p in self.positions.values())

    def get_position(self, symbol: str) -> Position:
        """Get or create position for symbol"""
        if symbol not in self.positions:
            self.positions[symbol] = Position(symbol=symbol)
        return self.positions[symbol]

    def to_dict(self) -> dict:
        return {
            'datetime': self.datetime,
            'cash': self.cash,
            'total_value': self.total_value,
            'positions_value': self.positions_value,
            'profit_loss': self.positions_profit_loss,
        }


@dataclass
class BacktestResult:
    """Backtest results"""
    portfolio_history: pd.DataFrame
    trades: List[Trade]
    daily_returns: pd.Series
    total_return: float = 0.0
    annual_return: float = 0.0
    sharpe_ratio: float = 0.0
    max_drawdown: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    total_trades: int = 0

    def summary(self) -> str:
        """Generate summary string"""
        return f"""
========================================
           Backtest Results
========================================
Total Return:      {self.total_return:>12.2%}
Annual Return:     {self.annual_return:>12.2%}
Sharpe Ratio:      {self.sharpe_ratio:>12.2f}
Max Drawdown:      {self.max_drawdown:>12.2%}
Win Rate:          {self.win_rate:>12.2%}
Profit Factor:     {self.profit_factor:>12.2f}
Total Trades:      {self.total_trades:>12d}
========================================
"""
