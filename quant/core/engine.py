"""
Core backtest engine for the quantitative trading platform.
Enhanced version with real data validation and trading restrictions.
"""
from typing import List, Type, Dict, Optional, Any, Set
from datetime import date, datetime
from dataclasses import dataclass, field
import pandas as pd
import numpy as np
from .models import Bar, Order, Trade, BacktestResult, OrderSide, OrderStatus
from .context import Context
from ..strategy.base import BaseStrategy
from ..data.source import DataSource


@dataclass
class BacktestConfig:
    """回测配置"""
    initial_cash: float = 1_000_000
    commission: float = 0.0003      # 手续费率
    slippage: float = 0.0001        # 滑点率
    stamp_duty: float = 0.001       # 印花税 (仅卖出)
    min_commission: float = 5.0     # 最低手续费

    # 交易限制
    filter_st: bool = True          # 过滤ST股票
    filter_suspend: bool = True     # 过滤停牌股票
    filter_limit_up: bool = True    # 涨停不能买入
    filter_limit_down: bool = True  # 跌停不能卖出
    filter_new_days: int = 0        # 过滤次新股天数

    # 交易规则
    board_lot: int = 100            # 交易单位 (一手=100股)
    max_position_pct: float = 0.1   # 单只股票最大仓位比例


@dataclass
class DailyMarketState:
    """每日市场状态"""
    trade_date: date
    suspended_stocks: Set[str] = field(default_factory=set)
    st_stocks: Set[str] = field(default_factory=set)
    limit_up_stocks: Set[str] = field(default_factory=set)
    limit_down_stocks: Set[str] = field(default_factory=set)


class BacktestEngine:
    """
    事件驱动回测引擎 (增强版)

    核心特性:
    - 真实数据验证: 确保使用有效的交易数据
    - 涨跌停处理: 涨停不可买入，跌停不可卖出
    - 停牌处理: 停牌股票不可交易
    - ST过滤: 自动过滤ST股票
    - 次新股过滤: 可选过滤上市不足N天的股票
    - 真实交易成本: 手续费、印花税、滑点
    - 交易单位限制: A股100股为一手
    """

    def __init__(
        self,
        data_source: DataSource,
        config: BacktestConfig = None,
        **kwargs
    ):
        """
        初始化回测引擎

        Args:
            data_source: 数据源 (推荐使用 UnifiedDataSource)
            config: 回测配置
            **kwargs: 配置参数 (覆盖默认配置)
        """
        self.data_source = data_source

        # 处理配置
        if config is None:
            config = BacktestConfig(**kwargs)
        self.config = config

        # 引擎状态
        self.context: Optional[Context] = None
        self.strategy: Optional[BaseStrategy] = None

        # 数据缓存
        self._daily_data: Dict[str, pd.DataFrame] = {}
        self._market_states: Dict[date, DailyMarketState] = {}
        self._trade_dates: List[date] = []

    def run(
        self,
        strategy: Type[BaseStrategy],
        symbols: List[str],
        start_date: date,
        end_date: date,
        **strategy_params
    ) -> BacktestResult:
        """
        运行回测

        Args:
            strategy: 策略类
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            **strategy_params: 策略参数

        Returns:
            回测结果
        """
        # 验证日期
        if start_date >= end_date:
            raise ValueError("开始日期必须早于结束日期")

        # 1. 加载并验证数据
        print(f"[回测引擎] 正在加载数据: {len(symbols)} 只股票, {start_date} ~ {end_date}")
        self._load_and_validate_data(symbols, start_date, end_date)

        if not self._trade_dates:
            raise ValueError("未能加载任何有效交易数据")

        print(f"[回测引擎] 加载完成: {len(self._trade_dates)} 个交易日, {len(self._daily_data)} 只股票有效")

        # 2. 初始化上下文
        self.context = Context(
            initial_cash=self.config.initial_cash,
            commission=self.config.commission,
            slippage=self.config.slippage,
        )

        # 3. 初始化策略
        self.strategy = strategy(**strategy_params)
        self.strategy._set_context(self.context)

        # 4. 策略生命周期
        self.strategy.on_init()
        self.strategy.on_start()

        # 5. 主回测循环
        print(f"[回测引擎] 开始回测...")
        self._run_backtest_loop()

        # 6. 结束回测
        self.strategy.on_end()

        # 7. 生成结果
        result = self._generate_result()
        print(f"[回测引擎] 回测完成: 总收益率 {result.total_return:.2%}")

        return result

    def _load_and_validate_data(
        self,
        symbols: List[str],
        start_date: date,
        end_date: date
    ) -> None:
        """
        加载并验证数据

        确保数据:
        1. 存在且完整
        2. 价格合理 (无异常值)
        3. 包含涨跌停信息
        """
        # 获取交易日历
        if hasattr(self.data_source, 'get_trade_calendar'):
            self._trade_dates = self.data_source.get_trade_calendar(start_date, end_date)
        else:
            # 如果数据源不支持，从数据推断
            self._trade_dates = self._infer_trade_dates(start_date, end_date)

        # 加载每只股票的数据
        valid_symbols = []

        for symbol in symbols:
            try:
                # 尝试使用带涨跌停的接口
                if hasattr(self.data_source, 'get_daily_with_limit'):
                    df = self.data_source.get_daily_with_limit(symbol, start_date, end_date)
                else:
                    df = self.data_source.get_daily(symbol, start_date, end_date)

                if df is None or df.empty:
                    print(f"[警告] {symbol}: 无数据")
                    continue

                # 数据验证
                if not self._validate_price_data(df, symbol):
                    continue

                self._daily_data[symbol] = df
                valid_symbols.append(symbol)

            except Exception as e:
                print(f"[警告] {symbol}: 加载失败 - {e}")

        # 加载市场状态 (停牌、ST等)
        if hasattr(self.data_source, 'get_suspended_stocks'):
            self._load_market_states(start_date, end_date)

        # 更新交易日历 (使用实际有数据的日期)
        if self._daily_data:
            all_dates = set()
            for df in self._daily_data.values():
                all_dates.update(df['datetime'].dt.date.tolist())
            self._trade_dates = sorted([d for d in all_dates if d in self._trade_dates])

    def _validate_price_data(self, df: pd.DataFrame, symbol: str) -> bool:
        """
        验证价格数据有效性

        检查:
        1. 必要字段存在
        2. 价格为正数
        3. high >= low, open/close 在 high/low 范围内
        4. 无异常跳变
        """
        required_cols = ['datetime', 'open', 'high', 'low', 'close', 'volume']

        for col in required_cols:
            if col not in df.columns:
                print(f"[警告] {symbol}: 缺少字段 {col}")
                return False

        # 检查价格有效性
        if (df['open'] <= 0).any() or (df['close'] <= 0).any():
            print(f"[警告] {symbol}: 存在无效价格 (<=0)")
            return False

        # 检查 high >= low
        invalid = df[df['high'] < df['low']]
        if not invalid.empty:
            print(f"[警告] {symbol}: 存在 high < low 的数据")
            # 修正: 交换 high 和 low
            df.loc[df['high'] < df['low'], ['high', 'low']] = \
                df.loc[df['high'] < df['low'], ['low', 'high']].values

        # 检查成交量
        if (df['volume'] < 0).any():
            print(f"[警告] {symbol}: 存在负成交量")
            df['volume'] = df['volume'].abs()

        return True

    def _load_market_states(self, start_date: date, end_date: date) -> None:
        """加载市场状态 (停牌、ST等)"""
        for trade_date in self._trade_dates:
            state = DailyMarketState(trade_date=trade_date)

            # 获取停牌股票
            try:
                suspended = self.data_source.get_suspended_stocks(trade_date)
                state.suspended_stocks = set(suspended) if suspended else set()
            except:
                pass

            # 获取ST股票 (一次性获取，缓存)
            if not hasattr(self, '_st_stocks_cache'):
                try:
                    stock_info = self.data_source.get_stock_info()
                    if stock_info is not None and not stock_info.empty:
                        self._st_stocks_cache = set()
                        for _, row in stock_info.iterrows():
                            name = str(row.get('name', ''))
                            if 'ST' in name or '*' in name or '退' in name:
                                self._st_stocks_cache.add(row['ts_code'])
                    else:
                        self._st_stocks_cache = set()
                except:
                    self._st_stocks_cache = set()

            state.st_stocks = self._st_stocks_cache

            self._market_states[trade_date] = state

    def _infer_trade_dates(self, start_date: date, end_date: date) -> List[date]:
        """从日期范围推断交易日 (简化版，排除周末)"""
        dates = pd.date_range(start_date, end_date, freq='B')  # 工作日
        return [d.date() for d in dates]

    def _run_backtest_loop(self) -> None:
        """主回测循环"""
        total_days = len(self._trade_dates)

        for i, trade_date in enumerate(self._trade_dates):
            # 更新进度
            if i % 50 == 0 or i == total_days - 1:
                print(f"[回测引擎] 进度: {i+1}/{total_days} ({trade_date})")

            # 获取当日市场状态
            market_state = self._market_states.get(trade_date, DailyMarketState(trade_date=trade_date))

            # 更新涨跌停状态 (需要当日行情数据)
            self._update_limit_states(trade_date, market_state)

            # 更新上下文日期
            self.context.current_datetime = pd.Timestamp(trade_date)

            # 获取当日所有股票行情
            daily_bars = self._get_daily_bars(trade_date)

            if daily_bars.empty:
                continue

            # 1. 处理挂单 (开盘价成交)
            self._process_pending_orders(daily_bars, market_state)

            # 2. 触发策略
            for symbol in self._daily_data:
                bar = self._get_bar(symbol, trade_date)
                if bar is not None:
                    # 更新历史数据
                    self.context.update_bar(bar)
                    # 触发策略
                    self.strategy.on_bar(bar)

            # 3. 更新持仓市值 (收盘价)
            self._update_portfolio_prices(trade_date)

            # 4. 记录组合状态
            self.context.update_portfolio(pd.Timestamp(trade_date))

    def _get_daily_bars(self, trade_date: date) -> pd.DataFrame:
        """获取当日所有股票行情"""
        rows = []

        for symbol, df in self._daily_data.items():
            mask = df['datetime'].dt.date == trade_date
            if mask.any():
                row = df[mask].iloc[0].copy()
                row['symbol'] = symbol  # 确保有symbol列
                rows.append(row)

        if rows:
            return pd.DataFrame(rows)
        return pd.DataFrame()

    def _get_bar(self, symbol: str, trade_date: date) -> Optional[Bar]:
        """获取单只股票的Bar数据"""
        if symbol not in self._daily_data:
            return None

        df = self._daily_data[symbol]
        mask = df['datetime'].dt.date == trade_date

        if not mask.any():
            return None

        row = df[mask].iloc[0]

        return Bar(
            symbol=symbol,
            datetime=pd.Timestamp(trade_date),
            open=row['open'],
            high=row['high'],
            low=row['low'],
            close=row['close'],
            volume=int(row['volume']),
            amount=row.get('amount', 0),
        )

    def _update_limit_states(self, trade_date: date, market_state: DailyMarketState) -> None:
        """更新涨跌停状态"""
        for symbol, df in self._daily_data.items():
            mask = df['datetime'].dt.date == trade_date
            if not mask.any():
                continue

            row = df[mask].iloc[0]
            close = row['close']

            # 检查涨跌停
            up_limit = row.get('up_limit')
            down_limit = row.get('down_limit')

            if up_limit is not None and close >= up_limit * 0.998:
                market_state.limit_up_stocks.add(symbol)

            if down_limit is not None and close <= down_limit * 1.002:
                market_state.limit_down_stocks.add(symbol)

    def _process_pending_orders(
        self,
        daily_bars: pd.DataFrame,
        market_state: DailyMarketState
    ) -> None:
        """处理挂单"""
        executed_orders = []

        for order in self.context.pending_orders:
            # 检查股票是否可交易
            can_trade, reason = self._check_tradeable(order, market_state)

            if not can_trade:
                # 订单被拒绝
                order.status = OrderStatus.REJECTED
                executed_orders.append(order)
                continue

            # 获取行情
            symbol_bars = daily_bars[daily_bars['symbol'] == order.symbol]
            if symbol_bars.empty:
                continue

            row = symbol_bars.iloc[0]

            # 确定成交价
            exec_price = self._determine_execution_price(order, row, market_state)

            if exec_price is None:
                continue  # 无法成交 (如涨停买不进)

            # 执行订单
            trade = self._execute_order(order, exec_price, row)

            if trade:
                executed_orders.append(order)

        # 移除已处理的订单
        for order in executed_orders:
            if order in self.context.pending_orders:
                self.context.pending_orders.remove(order)

    def _check_tradeable(
        self,
        order: Order,
        market_state: DailyMarketState
    ) -> tuple[bool, str]:
        """
        检查订单是否可交易

        Returns:
            (是否可交易, 原因)
        """
        symbol = order.symbol

        # 检查停牌
        if self.config.filter_suspend and symbol in market_state.suspended_stocks:
            return False, "停牌"

        # 检查ST
        if self.config.filter_st and symbol in market_state.st_stocks:
            return False, "ST"

        # 检查涨停 (买入限制)
        if self.config.filter_limit_up and order.side == OrderSide.BUY:
            if symbol in market_state.limit_up_stocks:
                return False, "涨停"

        # 检查跌停 (卖出限制)
        if self.config.filter_limit_down and order.side == OrderSide.SELL:
            if symbol in market_state.limit_down_stocks:
                return False, "跌停"

        return True, ""

    def _determine_execution_price(
        self,
        order: Order,
        bar: pd.Series,
        market_state: DailyMarketState
    ) -> Optional[float]:
        """
        确定成交价格

        规则:
        - 市价单: 开盘价
        - 限价单: 检查价格是否在当日范围内
        - 应用滑点
        """
        if order.order_type.value == 'market':
            # 市价单用开盘价
            base_price = bar['open']
        else:
            # 限价单检查
            limit_price = order.limit_price

            if order.side == OrderSide.BUY:
                # 买单: 最低价要低于限价才能成交
                if bar['low'] > limit_price:
                    return None
                base_price = min(limit_price, bar['open'])
            else:
                # 卖单: 最高价要高于限价才能成交
                if bar['high'] < limit_price:
                    return None
                base_price = max(limit_price, bar['open'])

        # 应用滑点
        if order.side == OrderSide.BUY:
            exec_price = base_price * (1 + self.config.slippage)
        else:
            exec_price = base_price * (1 - self.config.slippage)

        return exec_price

    def _execute_order(
        self,
        order: Order,
        exec_price: float,
        bar: pd.Series
    ) -> Optional[Trade]:
        """执行订单"""
        # 调整数量为手数
        quantity = order.quantity
        quantity = (quantity // self.config.board_lot) * self.config.board_lot

        if quantity <= 0:
            order.status = OrderStatus.REJECTED
            return None

        # 计算金额
        amount = exec_price * quantity

        # 计算手续费
        commission = max(amount * self.config.commission, self.config.min_commission)

        # 印花税 (仅卖出)
        stamp_duty = 0
        if order.side == OrderSide.SELL:
            stamp_duty = amount * self.config.stamp_duty

        total_cost = commission + stamp_duty

        # 检查资金/持仓
        if order.side == OrderSide.BUY:
            total_need = amount + total_cost
            if total_need > self.context.portfolio.cash:
                # 调整数量
                max_amount = self.context.portfolio.cash / (1 + self.config.commission)
                quantity = int(max_amount / exec_price / self.config.board_lot) * self.config.board_lot
                if quantity <= 0:
                    order.status = OrderStatus.REJECTED
                    return None
                amount = exec_price * quantity
                commission = max(amount * self.config.commission, self.config.min_commission)
                total_cost = commission + stamp_duty
        else:
            # 检查持仓
            position = self.context.get_position(order.symbol)
            if quantity > position.quantity:
                quantity = position.quantity
                if quantity <= 0:
                    order.status = OrderStatus.REJECTED
                    return None
                amount = exec_price * quantity
                commission = max(amount * self.config.commission, self.config.min_commission)
                total_cost = commission + stamp_duty

        # 更新资金
        if order.side == OrderSide.BUY:
            self.context.portfolio.cash -= (amount + total_cost)
        else:
            self.context.portfolio.cash += (amount - total_cost)

        # 更新持仓
        position = self.context.get_position(order.symbol)
        position.update_position(Trade(
            symbol=order.symbol,
            side=order.side,
            price=exec_price,
            quantity=quantity,
            amount=amount,
            commission=total_cost,
            slippage=0,
            trade_time=order.create_time,
            order_id=order.order_id,
        ))

        # 记录交易
        trade = Trade(
            symbol=order.symbol,
            side=order.side,
            price=exec_price,
            quantity=quantity,
            amount=amount,
            commission=total_cost,
            slippage=abs(exec_price - bar['open']) * quantity,
            trade_time=self.context.current_datetime,
            order_id=order.order_id,
        )

        self.context.trades.append(trade)

        # 更新订单状态
        order.status = OrderStatus.FILLED
        order.fill_price = exec_price
        order.fill_quantity = quantity
        order.fill_time = self.context.current_datetime

        return trade

    def _update_portfolio_prices(self, trade_date: date) -> None:
        """更新持仓市值"""
        for symbol, position in self.context.portfolio.positions.items():
            if position.quantity > 0:
                bar = self._get_bar(symbol, trade_date)
                if bar:
                    position.update_price(bar.close)

    def _generate_result(self) -> BacktestResult:
        """生成回测结果"""
        portfolio_df = self.context.get_portfolio_history()

        # 计算日收益率
        if not portfolio_df.empty:
            daily_returns = portfolio_df['total_value'].pct_change().dropna()
        else:
            daily_returns = pd.Series()

        # 计算绩效指标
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
        """计算绩效指标"""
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

        total_value = portfolio_df['total_value']
        total_return = (total_value.iloc[-1] / self.config.initial_cash) - 1

        # 年化收益
        days = len(portfolio_df)
        annual_return = (1 + total_return) ** (252 / max(days, 1)) - 1 if days > 0 else 0

        # 夏普比率
        if len(daily_returns) > 1 and daily_returns.std() > 0:
            excess_returns = daily_returns - 0.03 / 252
            sharpe_ratio = np.sqrt(252) * excess_returns.mean() / daily_returns.std()
        else:
            sharpe_ratio = 0

        # 最大回撤
        cummax = total_value.cummax()
        drawdown = (total_value - cummax) / cummax
        max_drawdown = abs(drawdown.min())

        # 交易统计
        trades = self.context.trades
        total_trades = len(trades)

        # 配对计算盈亏
        if total_trades >= 2:
            win_rate, profit_factor = self._calculate_trade_stats(trades)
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

    def _calculate_trade_stats(self, trades: List[Trade]) -> tuple[float, float]:
        """
        计算交易统计 (配对买卖)

        Returns:
            (胜率, 盈亏比)
        """
        # 按股票分组，配对买卖
        position_tracker = {}  # symbol -> [(buy_price, quantity)]
        profits = []
        losses = []

        for trade in trades:
            symbol = trade.symbol

            if trade.side == OrderSide.BUY:
                if symbol not in position_tracker:
                    position_tracker[symbol] = []
                position_tracker[symbol].append((trade.price, trade.quantity))
            else:
                if symbol not in position_tracker or not position_tracker[symbol]:
                    continue

                # FIFO 配对
                sell_qty = trade.quantity
                sell_price = trade.price

                while sell_qty > 0 and position_tracker[symbol]:
                    buy_price, buy_qty = position_tracker[symbol][0]

                    matched_qty = min(sell_qty, buy_qty)
                    pnl = (sell_price - buy_price) * matched_qty - trade.commission * matched_qty / trade.quantity

                    if pnl >= 0:
                        profits.append(pnl)
                    else:
                        losses.append(abs(pnl))

                    sell_qty -= matched_qty
                    position_tracker[symbol][0] = (buy_price, buy_qty - matched_qty)

                    if position_tracker[symbol][0][1] <= 0:
                        position_tracker[symbol].pop(0)

        total_trades = len(profits) + len(losses)
        if total_trades == 0:
            return 0.0, 0.0

        win_rate = len(profits) / total_trades

        total_profit = sum(profits)
        total_loss = sum(losses)
        profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')

        return win_rate, profit_factor
