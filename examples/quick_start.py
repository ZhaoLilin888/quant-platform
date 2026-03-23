"""
Quick Start Example - Run a simple backtest.
"""
import sys
sys.path.insert(0, '..')

from datetime import date
from quant import BacktestEngine
from quant.data import AkshareSource
from quant.strategy.examples import SMACrossStrategy


def main():
    # Create data source (Akshare is free, no token needed)
    data_source = AkshareSource()

    # Create backtest engine
    engine = BacktestEngine(
        data_source=data_source,
        initial_cash=1_000_000,  # 100万初始资金
        commission=0.0003,       # 万三手续费
        slippage=0.0001,         # 万一滑点
    )

    # Run backtest
    print("Running backtest...")
    print("=" * 50)

    result = engine.run(
        strategy=SMACrossStrategy,
        symbols=['000001', '600519'],  # 平安银行, 贵州茅台
        start_date=date(2023, 1, 1),
        end_date=date(2024, 1, 1),
        fast_period=5,
        slow_period=20,
    )

    # Print results
    print(result.summary())

    # Print first few trades
    if result.trades:
        print("\nRecent Trades:")
        print("-" * 70)
        for trade in result.trades[:5]:
            print(f"{trade.trade_time.date()} | {trade.symbol} | "
                  f"{trade.side.value.upper():4} | {trade.quantity:6d} shares @ {trade.price:.2f}")

    # Portfolio history
    print("\nPortfolio Value (first 5 days):")
    print(result.portfolio_history.head())


if __name__ == '__main__':
    main()
