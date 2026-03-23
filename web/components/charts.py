"""
Chart components for visualization
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Any, List, Optional


def render_portfolio_chart(
    result: Any,
    benchmark_data: pd.DataFrame = None,
    show_benchmark: bool = True
) -> None:
    """
    Render portfolio value chart with drawdown

    Args:
        result: BacktestResult object
        benchmark_data: Optional benchmark portfolio values
        show_benchmark: Whether to show benchmark comparison
    """
    df = result.portfolio_history
    initial_value = df['total_value'].iloc[0]

    # Calculate drawdown
    cummax = df['total_value'].cummax()
    drawdown = (df['total_value'] - cummax) / cummax * 100

    # Calculate normalized values (starting at 1.0)
    normalized = df['total_value'] / initial_value

    # Create subplots
    fig = make_subplots(
        rows=2, cols=1,
        row_heights=[0.7, 0.3],
        shared_xaxes=True,
        vertical_spacing=0.03,
        subplot_titles=('净值曲线', '回撤')
    )

    # Portfolio value (normalized)
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=normalized,
            mode='lines',
            name='策略净值',
            line=dict(color='#1f77b4', width=2),
        ),
        row=1, col=1
    )

    # Benchmark line if available
    if benchmark_data is not None and show_benchmark and not benchmark_data.empty:
        benchmark_normalized = benchmark_data / benchmark_data.iloc[0]
        fig.add_trace(
            go.Scatter(
                x=benchmark_normalized.index,
                y=benchmark_normalized.values,
                mode='lines',
                name='基准净值',
                line=dict(color='#ff7f0e', width=2, dash='dot'),
            ),
            row=1, col=1
        )

    # Initial line
    fig.add_hline(
        y=1.0,
        line_dash="dash",
        line_color="gray",
        opacity=0.5,
        row=1, col=1
    )

    # Drawdown
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=drawdown,
            mode='lines',
            name='回撤',
            line=dict(color='#d62728', width=1),
            fill='tozeroy',
            fillcolor='rgba(214, 39, 40, 0.3)'
        ),
        row=2, col=1
    )

    fig.update_layout(
        height=500,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=0, r=0, t=30, b=0),
        hovermode='x unified'
    )

    fig.update_xaxes(title_text="日期", row=2, col=1)
    fig.update_yaxes(title_text="净值", row=1, col=1)
    fig.update_yaxes(title_text="回撤 (%)", row=2, col=1)

    st.plotly_chart(fig, use_container_width=True)


def render_kline_with_signals(
    symbol: str,
    bars_df: pd.DataFrame,
    trades: List[Any],
    indicators: dict = None
) -> None:
    """
    Render K-line chart with buy/sell signals

    Args:
        symbol: Stock symbol
        bars_df: DataFrame with OHLCV data
        trades: List of trades for this symbol
        indicators: Optional dict of indicator name -> values
    """
    if bars_df.empty:
        st.info(f"暂无 {symbol} 的K线数据")
        return

    # Create figure
    fig = make_subplots(
        rows=2, cols=1,
        row_heights=[0.7, 0.3],
        shared_xaxes=True,
        vertical_spacing=0.03
    )

    # Candlestick
    fig.add_trace(
        go.Candlestick(
            x=bars_df['datetime'] if 'datetime' in bars_df.columns else bars_df.index,
            open=bars_df['open'],
            high=bars_df['high'],
            low=bars_df['low'],
            close=bars_df['close'],
            name='K线',
            increasing_line_color='#ec0000',
            decreasing_line_color='#00da3c'
        ),
        row=1, col=1
    )

    # Add indicators
    if indicators:
        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']
        for i, (name, values) in enumerate(indicators.items()):
            fig.add_trace(
                go.Scatter(
                    x=bars_df['datetime'] if 'datetime' in bars_df.columns else bars_df.index,
                    y=values,
                    mode='lines',
                    name=name,
                    line=dict(color=colors[i % len(colors)], width=1)
                ),
                row=1, col=1
            )

    # Add buy/sell signals
    buy_trades = [t for t in trades if t.symbol == symbol and t.side.value == 'buy']
    sell_trades = [t for t in trades if t.symbol == symbol and t.side.value == 'sell']

    # Buy signals
    if buy_trades:
        buy_dates = [t.trade_time for t in buy_trades]
        buy_prices = [t.price for t in buy_trades]
        fig.add_trace(
            go.Scatter(
                x=buy_dates,
                y=buy_prices,
                mode='markers',
                name='买入',
                marker=dict(
                    symbol='triangle-up',
                    size=12,
                    color='#00da3c',
                    line=dict(width=1, color='white')
                )
            ),
            row=1, col=1
        )

    # Sell signals
    if sell_trades:
        sell_dates = [t.trade_time for t in sell_trades]
        sell_prices = [t.price for t in sell_trades]
        fig.add_trace(
            go.Scatter(
                x=sell_dates,
                y=sell_prices,
                mode='markers',
                name='卖出',
                marker=dict(
                    symbol='triangle-down',
                    size=12,
                    color='#ec0000',
                    line=dict(width=1, color='white')
                )
            ),
            row=1, col=1
        )

    # Volume
    colors = ['#ec0000' if bars_df['close'].iloc[i] >= bars_df['open'].iloc[i] else '#00da3c'
              for i in range(len(bars_df))]
    fig.add_trace(
        go.Bar(
            x=bars_df['datetime'] if 'datetime' in bars_df.columns else bars_df.index,
            y=bars_df['volume'],
            name='成交量',
            marker_color=colors,
            opacity=0.7
        ),
        row=2, col=1
    )

    fig.update_layout(
        title=f'{symbol} K线图',
        height=600,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=0, r=0, t=40, b=0),
        xaxis_rangeslider_visible=False
    )

    fig.update_yaxes(title_text="价格", row=1, col=1)
    fig.update_yaxes(title_text="成交量", row=2, col=1)

    st.plotly_chart(fig, use_container_width=True)


def render_monthly_returns(result: Any) -> None:
    """Render monthly returns heatmap"""
    df = result.portfolio_history

    if df.empty:
        return

    # Calculate monthly returns
    monthly = df['total_value'].resample('M').last()
    monthly_returns = monthly.pct_change().dropna() * 100

    if monthly_returns.empty:
        st.info("数据不足，无法生成月度收益图")
        return

    # Create month/year pivot
    monthly_df = pd.DataFrame({
        'year': monthly_returns.index.year,
        'month': monthly_returns.index.month,
        'return': monthly_returns.values
    })

    # Pivot table
    pivot = monthly_df.pivot(index='year', columns='month', values='return')

    # Month names
    month_names = ['1月', '2月', '3月', '4月', '5月', '6月',
                   '7月', '8月', '9月', '10月', '11月', '12月']
    pivot.columns = [month_names[m-1] for m in pivot.columns]

    # Create heatmap
    fig = go.Figure(data=go.Heatmap(
        z=pivot.values,
        x=pivot.columns,
        y=pivot.index.astype(str),
        colorscale=[
            [0, '#d62728'],
            [0.5, '#ffffff'],
            [1, '#2ca02c']
        ],
        zmid=0,
        text=[[f'{v:.1f}%' if not np.isnan(v) else '' for v in row] for row in pivot.values],
        texttemplate='%{text}',
        textfont={'size': 10},
        hovertemplate='%{y}年%{x}: %{z:.1f}%<extra></extra>'
    ))

    fig.update_layout(
        title='月度收益热力图 (%)',
        height=300,
        margin=dict(l=0, r=0, t=40, b=0),
        xaxis_title='',
        yaxis_title=''
    )

    st.plotly_chart(fig, use_container_width=True)


def render_daily_returns_chart(result: Any) -> None:
    """Render daily returns histogram"""
    returns = result.daily_returns * 100

    if returns.empty:
        return

    fig = go.Figure()

    fig.add_trace(
        go.Histogram(
            x=returns,
            nbinsx=50,
            name='日收益率',
            marker_color='#1f77b4',
            opacity=0.7
        )
    )

    # Add mean line
    mean_return = returns.mean()
    fig.add_vline(
        x=mean_return,
        line_dash="dash",
        line_color="red",
        annotation_text=f'均值: {mean_return:.2f}%'
    )

    fig.update_layout(
        title='日收益率分布',
        xaxis_title='日收益率 (%)',
        yaxis_title='频数',
        height=300,
        margin=dict(l=0, r=0, t=40, b=0),
        bargap=0.1
    )

    st.plotly_chart(fig, use_container_width=True)


def render_rolling_sharpe(result: Any, window: int = 20) -> None:
    """Render rolling Sharpe ratio chart"""
    returns = result.daily_returns

    if len(returns) < window:
        return

    # Calculate rolling Sharpe
    rolling_mean = returns.rolling(window).mean()
    rolling_std = returns.rolling(window).std()
    rolling_sharpe = (rolling_mean / rolling_std) * np.sqrt(252)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=rolling_sharpe.index,
            y=rolling_sharpe.values,
            mode='lines',
            name=f'{window}日滚动夏普',
            line=dict(color='#1f77b4', width=1)
        )
    )

    fig.add_hline(
        y=1.0,
        line_dash="dash",
        line_color="green",
        annotation_text="夏普=1"
    )

    fig.add_hline(
        y=0,
        line_dash="dot",
        line_color="gray",
        opacity=0.5
    )

    fig.update_layout(
        title=f'{window}日滚动夏普比率',
        xaxis_title='日期',
        yaxis_title='夏普比率',
        height=250,
        margin=dict(l=0, r=0, t=40, b=0)
    )

    st.plotly_chart(fig, use_container_width=True)
