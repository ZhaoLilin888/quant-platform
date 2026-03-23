"""
Strategy configuration page
"""
import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from quant.strategy.base import BaseStrategy
from quant.core.models import Bar


def render_strategy_template():
    """Render strategy code template"""
    template = '''
from quant.strategy import BaseStrategy
from quant.core.models import Bar


class MyStrategy(BaseStrategy):
    """
    My custom strategy
    """

    def on_init(self):
        """Initialize strategy parameters"""
        self.lookback = 20

    def on_bar(self, bar: Bar):
        """Process each bar"""
        # Get historical data
        history = self.history(bar.symbol, self.lookback)
        if len(history) < self.lookback:
            return

        # Your strategy logic here
        closes = [b.close for b in history]
        avg = sum(closes) / len(closes)

        position = self.get_position(bar.symbol)

        if bar.close > avg and position.quantity == 0:
            # Buy signal
            shares = int(self.cash * 0.9 / bar.close / 100) * 100
            if shares > 0:
                self.buy(bar.symbol, shares)

        elif bar.close < avg and position.quantity > 0:
            # Sell signal
            self.sell(bar.symbol, position.quantity)
'''
    return template


def main():
    st.set_page_config(page_title="策略配置", page_icon="⚙️", layout="wide")

    st.title("⚙️ 策略配置")

    tab1, tab2, tab3 = st.tabs(["内置策略", "策略模板", "策略开发指南"])

    with tab1:
        st.header("内置策略列表")

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📈 双均线策略 (SMA Cross)")
            st.markdown("""
            **原理**: 当短期均线上穿长期均线时买入，下穿时卖出。

            **参数**:
            - `fast_period`: 快线周期，默认 5
            - `slow_period`: 慢线周期，默认 20
            - `position_pct`: 仓位比例，默认 0.9

            **适用场景**: 趋势明显的市场
            """)

        with col2:
            st.subheader("📊 动量策略 (Momentum)")
            st.markdown("""
            **原理**: 基于价格动量进行交易，动量转正买入，转负卖出。

            **参数**:
            - `lookback`: 回看周期，默认 20
            - `position_pct`: 仓位比例，默认 0.9

            **适用场景**: 趋势延续性强的市场
            """)

    with tab2:
        st.header("策略代码模板")
        st.code(render_strategy_template(), language="python")

        if st.button("📋 复制模板"):
            st.info("请手动复制上方代码")

    with tab3:
        st.header("策略开发指南")

        st.markdown("""
        ### 1. 策略基类

        所有策略必须继承 `BaseStrategy` 类，并实现 `on_bar` 方法：

        ```python
        from quant.strategy import BaseStrategy
        from quant.core.models import Bar

        class MyStrategy(BaseStrategy):
            def on_bar(self, bar: Bar):
                # 策略逻辑
                pass
        ```

        ### 2. 生命周期钩子

        | 方法 | 说明 |
        |------|------|
        | `on_init()` | 策略初始化时调用 |
        | `on_start()` | 回测开始时调用 |
        | `on_bar(bar)` | 每根K线触发 (必须实现) |
        | `on_end()` | 回测结束时调用 |

        ### 3. 交易接口

        | 方法 | 说明 |
        |------|------|
        | `buy(symbol, quantity, limit_price)` | 买入 |
        | `sell(symbol, quantity, limit_price)` | 卖出 |
        | `close_position(symbol)` | 平仓 |

        ### 4. 数据访问

        | 属性/方法 | 说明 |
        |-----------|------|
        | `self.cash` | 当前现金 |
        | `self.total_value` | 总资产 |
        | `self.history(symbol, length)` | 历史K线 |
        | `self.get_position(symbol)` | 当前持仓 |

        ### 5. 完整示例

        ```python
        class MyStrategy(BaseStrategy):
            def __init__(self, period=20):
                super().__init__()
                self.period = period

            def on_bar(self, bar: Bar):
                # 获取历史数据
                history = self.history(bar.symbol, self.period + 1)
                if len(history) < self.period:
                    return

                # 计算指标
                closes = [b.close for b in history]
                ma = sum(closes) / len(closes)

                # 交易逻辑
                position = self.get_position(bar.symbol)

                if bar.close > ma and position.quantity == 0:
                    shares = int(self.cash * 0.9 / bar.close / 100) * 100
                    if shares > 0:
                        self.buy(bar.symbol, shares)

                elif bar.close < ma and position.quantity > 0:
                    self.sell(bar.symbol, position.quantity)
        ```
        """)


if __name__ == "__main__":
    main()
