"""
测试增强版回测引擎
验证真实数据回测功能
"""
import sys
sys.path.insert(0, '/home/dev/quant-platform')

from datetime import date
from quant import BacktestEngine, BacktestConfig
from quant.data import UnifiedDataSource
from quant.strategy import BaseStrategy
from quant.core.models import Bar


class TestStrategy(BaseStrategy):
    """测试策略: 简单双均线"""

    def __init__(self, fast_period=5, slow_period=20):
        super().__init__()
        self.fast_period = fast_period
        self.slow_period = slow_period

    def on_bar(self, bar: Bar):
        history = self.history(bar.symbol, self.slow_period + 1)
        if len(history) < self.slow_period:
            return

        closes = [b.close for b in history]
        fast_ma = sum(closes[-self.fast_period:]) / self.fast_period
        slow_ma = sum(closes[-self.slow_period:]) / self.slow_period

        prev_fast = sum(closes[-self.fast_period-1:-1]) / self.fast_period
        prev_slow = sum(closes[-self.slow_period-1:-1]) / self.slow_period

        position = self.get_position(bar.symbol)

        # 金叉买入
        if prev_fast <= prev_slow and fast_ma > slow_ma:
            if position.quantity == 0:
                cash = self.cash * 0.9
                shares = int(cash / bar.close / 100) * 100
                if shares > 0:
                    self.buy(bar.symbol, shares)
                    self.log(f"买入 {bar.symbol}: {shares}股 @ {bar.close:.2f}")

        # 死叉卖出
        elif prev_fast >= prev_slow and fast_ma < slow_ma:
            if position.quantity > 0:
                self.sell(bar.symbol, position.quantity)
                self.log(f"卖出 {bar.symbol}: {position.quantity}股 @ {bar.close:.2f}")


def main():
    print("=" * 60)
    print("增强版回测引擎测试")
    print("=" * 60)

    # 初始化数据源
    print("\n[1] 初始化数据源...")
    data_source = UnifiedDataSource()
    print("    ✅ UnifiedDataSource 初始化成功")

    # 配置回测参数
    print("\n[2] 配置回测参数...")
    config = BacktestConfig(
        initial_cash=1_000_000,
        commission=0.0003,       # 万三手续费
        slippage=0.0001,         # 万一滑点
        stamp_duty=0.001,        # 千一印花税 (卖出)
        min_commission=5.0,      # 最低5元手续费
        filter_st=True,          # 过滤ST
        filter_suspend=True,     # 过滤停牌
        filter_limit_up=True,    # 涨停不买
        filter_limit_down=True,  # 跌停不卖
    )
    print(f"    初始资金: {config.initial_cash:,.0f}")
    print(f"    手续费率: {config.commission:.4%}")
    print(f"    印花税率: {config.stamp_duty:.4%}")
    print(f"    涨跌停过滤: 开启")

    # 创建引擎
    print("\n[3] 创建回测引擎...")
    engine = BacktestEngine(data_source=data_source, config=config)
    print("    ✅ 引擎创建成功")

    # 运行回测
    print("\n[4] 运行回测...")
    print("-" * 40)

    result = engine.run(
        strategy=TestStrategy,
        symbols=['000001.SZ', '600519.SH', '600036.SH'],
        start_date=date(2024, 1, 1),
        end_date=date(2024, 3, 31),
        fast_period=5,
        slow_period=20,
    )

    # 输出结果
    print("\n" + "=" * 60)
    print("回测结果")
    print("=" * 60)

    print(f"\n【绩效指标】")
    print(f"  总收益率:     {result.total_return:>10.2%}")
    print(f"  年化收益率:   {result.annual_return:>10.2%}")
    print(f"  夏普比率:     {result.sharpe_ratio:>10.2f}")
    print(f"  最大回撤:     {result.max_drawdown:>10.2%}")
    print(f"  总交易次数:   {result.total_trades:>10d}")
    print(f"  胜率:         {result.win_rate:>10.2%}")
    print(f"  盈亏比:       {result.profit_factor:>10.2f}")

    print(f"\n【资金变化】")
    print(f"  初始资金:     ¥{result.portfolio_history['total_value'].iloc[0]:>12,.0f}")
    print(f"  最终资金:     ¥{result.portfolio_history['total_value'].iloc[-1]:>12,.0f}")

    if result.trades:
        print(f"\n【交易记录】(共 {len(result.trades)} 笔)")
        print("-" * 70)
        print(f"{'日期':<12} {'股票':<10} {'方向':<4} {'价格':<8} {'数量':<8} {'金额':<12}")
        print("-" * 70)
        for trade in result.trades[-10:]:  # 显示最近10笔
            direction = "买入" if trade.side.value == "buy" else "卖出"
            print(f"{trade.trade_time.strftime('%Y-%m-%d'):<12} {trade.symbol:<10} {direction:<4} "
                  f"{trade.price:>7.2f} {trade.quantity:>7d} ¥{trade.amount:>10,.0f}")

    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)


if __name__ == '__main__':
    main()
