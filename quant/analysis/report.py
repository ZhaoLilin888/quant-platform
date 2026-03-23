"""
Backtest report generation and visualization.
"""
from typing import Optional
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from .metrics import calculate_all_metrics


class BacktestReport:
    """Generate backtest report with charts"""

    def __init__(self, result):
        """
        Initialize report generator.

        Args:
            result: BacktestResult object
        """
        self.result = result
        self.metrics = calculate_all_metrics(
            result.portfolio_history,
            result.daily_returns,
            result.trades
        )

    def summary(self) -> str:
        """Generate text summary"""
        return f"""
{'='*60}
                 BACKTEST PERFORMANCE REPORT
{'='*60}
Period: {self.result.portfolio_history.index[0]} to {self.result.portfolio_history.index[-1]}

PERFORMANCE METRICS
{'-'*40}
Total Return:           {self.metrics['total_return']:>12.2%}
Annual Return:          {self.metrics['annual_return']:>12.2%}
Sharpe Ratio:           {self.metrics['sharpe_ratio']:>12.2f}
Sortino Ratio:          {self.metrics['sortino_ratio']:>12.2f}
Max Drawdown:           {self.metrics['max_drawdown']:>12.2%}
Annual Volatility:      {self.metrics['volatility']:>12.2%}

TRADING STATISTICS
{'-'*40}
Total Trades:           {self.result.total_trades:>12d}
Win Rate:               {self.result.win_rate:>12.2%}
{'='*60}
"""

    def plot_portfolio(self, save_path: Optional[str] = None) -> None:
        """Plot portfolio value over time"""
        fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)

        df = self.result.portfolio_history

        # Portfolio value
        ax1 = axes[0]
        ax1.plot(df.index, df['total_value'], label='Portfolio Value', color='blue')
        ax1.axhline(y=df['total_value'].iloc[0], color='gray', linestyle='--', alpha=0.5)
        ax1.set_ylabel('Portfolio Value')
        ax1.set_title('Portfolio Performance')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # Drawdown
        ax2 = axes[1]
        cummax = df['total_value'].cummax()
        drawdown = (df['total_value'] - cummax) / cummax * 100
        ax2.fill_between(df.index, drawdown, 0, color='red', alpha=0.3)
        ax2.set_ylabel('Drawdown (%)')
        ax2.set_title('Drawdown')
        ax2.grid(True, alpha=0.3)

        # Daily returns
        ax3 = axes[2]
        returns = self.result.daily_returns * 100
        ax3.bar(df.index[1:], returns, color=['green' if r >= 0 else 'red' for r in returns], alpha=0.7)
        ax3.set_ylabel('Daily Return (%)')
        ax3.set_title('Daily Returns')
        ax3.grid(True, alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150)
            print(f"Chart saved to {save_path}")
        else:
            plt.show()

    def to_html(self, save_path: str) -> None:
        """Generate HTML report"""
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Backtest Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        h1 {{ color: #333; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
        th {{ background-color: #4CAF50; color: white; }}
        tr:nth-child(even) {{ background-color: #f2f2f2; }}
        .positive {{ color: green; }}
        .negative {{ color: red; }}
    </style>
</head>
<body>
    <h1>Backtest Performance Report</h1>
    <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

    <h2>Performance Summary</h2>
    <table>
        <tr><th>Metric</th><th>Value</th></tr>
        <tr><td>Total Return</td><td class="{'positive' if self.metrics['total_return'] >= 0 else 'negative'}">{self.metrics['total_return']:.2%}</td></tr>
        <tr><td>Annual Return</td><td class="{'positive' if self.metrics['annual_return'] >= 0 else 'negative'}">{self.metrics['annual_return']:.2%}</td></tr>
        <tr><td>Sharpe Ratio</td><td>{self.metrics['sharpe_ratio']:.2f}</td></tr>
        <tr><td>Max Drawdown</td><td class="negative">{self.metrics['max_drawdown']:.2%}</td></tr>
        <tr><td>Total Trades</td><td>{self.result.total_trades}</td></tr>
        <tr><td>Win Rate</td><td>{self.result.win_rate:.2%}</td></tr>
    </table>

    <h2>Trade History (Last 20 Trades)</h2>
    <table>
        <tr><th>Time</th><th>Symbol</th><th>Side</th><th>Price</th><th>Quantity</th><th>Amount</th></tr>
        {''.join([f"<tr><td>{t.trade_time}</td><td>{t.symbol}</td><td>{t.side.value}</td><td>{t.price:.2f}</td><td>{t.quantity}</td><td>{t.amount:.2f}</td></tr>" for t in self.result.trades[-20:]])}
    </table>
</body>
</html>
"""
        with open(save_path, 'w') as f:
            f.write(html)
        print(f"HTML report saved to {save_path}")
