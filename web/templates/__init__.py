"""
Strategy templates package
"""

BLANK_TEMPLATE = '''from quant.strategy import BaseStrategy
from quant.core.models import Bar


class MyStrategy(BaseStrategy):
    """
    我的策略

    策略描述: 在这里描述你的策略逻辑
    """

    def __init__(self, param1=20):
        super().__init__()
        self.param1 = param1

    def on_bar(self, bar: Bar):
        """每根K线触发一次"""
        # 获取历史数据
        history = self.history(bar.symbol, self.param1)
        if len(history) < self.param1:
            return

        # TODO: 在这里实现你的策略逻辑

        # 示例: 计算均线
        closes = [b.close for b in history]
        ma = sum(closes) / len(closes)

        # 获取当前持仓
        position = self.get_position(bar.symbol)

        # 示例: 价格上穿均线买入
        if bar.close > ma and position.quantity == 0:
            shares = int(self.cash * 0.9 / bar.close / 100) * 100
            if shares > 0:
                self.buy(bar.symbol, shares)

        # 示例: 价格下穿均线卖出
        elif bar.close < ma and position.quantity > 0:
            self.sell(bar.symbol, position.quantity)
'''

SMA_CROSS_TEMPLATE = '''from quant.strategy import BaseStrategy
from quant.core.models import Bar


class SMACrossStrategy(BaseStrategy):
    """
    双均线交叉策略

    策略逻辑:
    - 快线上穿慢线(金叉)时买入
    - 快线下穿慢线(死叉)时卖出
    """

    def __init__(self, fast_period=5, slow_period=20, position_pct=0.9):
        super().__init__()
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.position_pct = position_pct

    def on_bar(self, bar: Bar):
        # 需要足够的历史数据
        history = self.history(bar.symbol, self.slow_period + 1)
        if len(history) < self.slow_period:
            return

        # 计算均线
        closes = [b.close for b in history]

        fast_ma = sum(closes[-self.fast_period:]) / self.fast_period
        slow_ma = sum(closes[-self.slow_period:]) / self.slow_period

        prev_fast = sum(closes[-self.fast_period-1:-1]) / self.fast_period
        prev_slow = sum(closes[-self.slow_period-1:-1]) / self.slow_period

        position = self.get_position(bar.symbol)

        # 金叉买入
        if prev_fast <= prev_slow and fast_ma > slow_ma:
            if position.quantity == 0:
                cash = self.cash * self.position_pct
                shares = int(cash / bar.close / 100) * 100
                if shares > 0:
                    self.buy(bar.symbol, shares)

        # 死叉卖出
        elif prev_fast >= prev_slow and fast_ma < slow_ma:
            if position.quantity > 0:
                self.sell(bar.symbol, position.quantity)
'''

MACD_TEMPLATE = '''from quant.strategy import BaseStrategy
from quant.core.models import Bar
import numpy as np


class MACDStrategy(BaseStrategy):
    """
    MACD金叉死叉策略

    策略逻辑:
    - MACD上穿信号线(金叉)买入
    - MACD下穿信号线(死叉)卖出
    """

    def __init__(self, fast_period=12, slow_period=26, signal_period=9, position_pct=0.9):
        super().__init__()
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.signal_period = signal_period
        self.position_pct = position_pct

    def on_init(self):
        self._prev_macd = 0
        self._prev_signal = 0

    def on_bar(self, bar: Bar):
        lookback = self.slow_period + self.signal_period + 1
        history = self.history(bar.symbol, lookback)

        if len(history) < lookback:
            return

        closes = [b.close for b in history]

        # 计算EMA
        ema_fast = self._ema(closes, self.fast_period)
        ema_slow = self._ema(closes, self.slow_period)

        # 计算MACD
        macd = ema_fast - ema_slow

        # 信号线
        alpha = 2 / (self.signal_period + 1)
        signal = macd * alpha + self._prev_signal * (1 - alpha)
        self._prev_signal = signal

        position = self.get_position(bar.symbol)

        # 金叉买入
        if macd > signal and self._prev_macd <= self._prev_signal:
            if position.quantity == 0:
                cash = self.cash * self.position_pct
                shares = int(cash / bar.close / 100) * 100
                if shares > 0:
                    self.buy(bar.symbol, shares)

        # 死叉卖出
        elif macd < signal and self._prev_macd >= self._prev_signal:
            if position.quantity > 0:
                self.sell(bar.symbol, position.quantity)

        self._prev_macd = macd

    def _ema(self, data, period):
        """计算指数移动平均"""
        multiplier = 2 / (period + 1)
        ema = data[0]
        for price in data[1:]:
            ema = (price - ema) * multiplier + ema
        return ema
'''

RSI_TEMPLATE = '''from quant.strategy import BaseStrategy
from quant.core.models import Bar
import numpy as np


class RSIStrategy(BaseStrategy):
    """
    RSI超买超卖策略

    策略逻辑:
    - RSI低于超卖线时买入
    - RSI高于超买线时卖出
    """

    def __init__(self, period=14, oversold=30, overbought=70, position_pct=0.9):
        super().__init__()
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
        self.position_pct = position_pct

    def on_bar(self, bar: Bar):
        history = self.history(bar.symbol, self.period + 1)

        if len(history) < self.period + 1:
            return

        closes = [b.close for b in history]

        # 计算RSI
        rsi = self._calculate_rsi(closes)

        position = self.get_position(bar.symbol)

        # RSI超卖买入
        if rsi < self.oversold and position.quantity == 0:
            cash = self.cash * self.position_pct
            shares = int(cash / bar.close / 100) * 100
            if shares > 0:
                self.buy(bar.symbol, shares)

        # RSI超买卖出
        elif rsi > self.overbought and position.quantity > 0:
            self.sell(bar.symbol, position.quantity)

    def _calculate_rsi(self, closes):
        """计算RSI指标"""
        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gain = np.mean(gains[-self.period:])
        avg_loss = np.mean(losses[-self.period:])

        if avg_loss == 0:
            return 100

        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
'''

BOLLINGER_TEMPLATE = '''from quant.strategy import BaseStrategy
from quant.core.models import Bar
import numpy as np


class BollingerStrategy(BaseStrategy):
    """
    布林带策略

    策略逻辑:
    - 价格触及下轨买入
    - 价格触及上轨卖出
    """

    def __init__(self, period=20, std_dev=2.0, position_pct=0.9):
        super().__init__()
        self.period = period
        self.std_dev = std_dev
        self.position_pct = position_pct

    def on_bar(self, bar: Bar):
        history = self.history(bar.symbol, self.period)

        if len(history) < self.period:
            return

        closes = [b.close for b in history]

        # 计算布林带
        middle = np.mean(closes)
        std = np.std(closes)

        upper = middle + self.std_dev * std
        lower = middle - self.std_dev * std

        position = self.get_position(bar.symbol)

        # 触及下轨买入
        if bar.close <= lower and position.quantity == 0:
            cash = self.cash * self.position_pct
            shares = int(cash / bar.close / 100) * 100
            if shares > 0:
                self.buy(bar.symbol, shares)

        # 触及上轨卖出
        elif bar.close >= upper and position.quantity > 0:
            self.sell(bar.symbol, position.quantity)
'''

TEMPLATES = {
    "空白模板": BLANK_TEMPLATE,
    "双均线策略": SMA_CROSS_TEMPLATE,
    "MACD策略": MACD_TEMPLATE,
    "RSI策略": RSI_TEMPLATE,
    "布林带策略": BOLLINGER_TEMPLATE,
}


def get_template(name: str) -> str:
    """Get strategy template by name"""
    return TEMPLATES.get(name, BLANK_TEMPLATE)


def get_template_names() -> list:
    """Get list of template names"""
    return list(TEMPLATES.keys())
