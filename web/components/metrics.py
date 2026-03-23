"""
Metrics components for displaying performance indicators
"""
import streamlit as st
import pandas as pd
import numpy as np
from typing import Any


def render_metrics(result: Any) -> None:
    """Render basic performance metrics"""
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        delta_color = "normal" if result.total_return >= 0 else "inverse"
        st.metric(
            "总收益率",
            f"{result.total_return:.2%}",
            delta=f"{result.total_return:.2%}",
            delta_color=delta_color
        )

    with col2:
        st.metric(
            "年化收益率",
            f"{result.annual_return:.2%}",
            delta=f"{result.annual_return:.2%}",
            delta_color="normal" if result.annual_return >= 0 else "inverse"
        )

    with col3:
        sharpe_color = "normal" if result.sharpe_ratio > 1 else "inverse"
        st.metric(
            "夏普比率",
            f"{result.sharpe_ratio:.2f}"
        )

    with col4:
        st.metric(
            "最大回撤",
            f"{result.max_drawdown:.2%}",
            delta=f"-{result.max_drawdown:.2%}",
            delta_color="inverse"
        )

    st.markdown("---")

    col5, col6, col7, col8 = st.columns(4)

    with col5:
        st.metric("初始资金", f"¥{result.portfolio_history['total_value'].iloc[0]:,.0f}")

    with col6:
        st.metric("最终资金", f"¥{result.portfolio_history['total_value'].iloc[-1]:,.0f}")

    with col7:
        st.metric("交易次数", f"{result.total_trades}")

    with col8:
        st.metric("胜率", f"{result.win_rate:.1%}")


def render_extended_metrics(result: Any, benchmark_return: float = None) -> None:
    """Render extended performance metrics with benchmark comparison"""

    # First row: Core metrics
    st.markdown("#### 📊 核心指标")
    cols = st.columns(4)

    metrics_data = [
        ("总收益率", result.total_return, "{:.2%}", True),
        ("年化收益率", result.annual_return, "{:.2%}", True),
        ("夏普比率", result.sharpe_ratio, "{:.2f}", False),
        ("最大回撤", result.max_drawdown, "{:.2%}", False),
    ]

    for col, (name, value, fmt, is_return) in enumerate(cols):
        with col:
            delta = value if is_return else None
            delta_fmt = fmt.format(delta) if delta else None
            st.metric(
                name,
                fmt.format(value),
                delta=delta_fmt,
                delta_color="normal" if is_return and value >= 0 else "inverse"
            )

    # Second row: Extended metrics
    st.markdown("#### 📈 扩展指标")
    cols = st.columns(4)

    # Calculate additional metrics
    daily_returns = result.daily_returns
    portfolio_df = result.portfolio_history

    # Sortino ratio
    if len(daily_returns) > 1:
        downside_returns = daily_returns[daily_returns < 0]
        downside_std = downside_returns.std() if len(downside_returns) > 0 else 0
        sortino = np.sqrt(252) * daily_returns.mean() / downside_std if downside_std > 0 else 0
    else:
        sortino = 0

    # Calmar ratio
    calmar = result.annual_return / result.max_drawdown if result.max_drawdown > 0 else 0

    # Volatility
    volatility = daily_returns.std() * np.sqrt(252) if len(daily_returns) > 1 else 0

    # Win rate and profit factor
    win_rate = result.win_rate
    profit_factor = result.profit_factor

    extended_data = [
        ("Sortino比率", sortino, "{:.2f}"),
        ("Calmar比率", calmar, "{:.2f}"),
        ("年化波动率", volatility, "{:.2%}"),
        ("盈亏比", profit_factor, "{:.2f}"),
    ]

    for col, (name, value, fmt) in enumerate(cols):
        with col:
            st.metric(name, fmt.format(value))

    # Third row: Trading statistics
    st.markdown("#### 📋 交易统计")
    cols = st.columns(4)

    trade_stats = [
        ("初始资金", result.portfolio_history['total_value'].iloc[0], "¥{:,.0f}"),
        ("最终资金", result.portfolio_history['total_value'].iloc[-1], "¥{:,.0f}"),
        ("交易次数", result.total_trades, "{:d}"),
        ("胜率", win_rate, "{:.1%}"),
    ]

    for col, (name, value, fmt) in enumerate(cols):
        with col:
            st.metric(name, fmt.format(value))

    # Benchmark comparison if available
    if benchmark_return is not None:
        st.markdown("#### 📊 基准对比")
        cols = st.columns(3)

        excess_return = result.total_return - benchmark_return

        with cols[0]:
            st.metric("策略收益", f"{result.total_return:.2%}")
        with cols[1]:
            st.metric("基准收益", f"{benchmark_return:.2%}")
        with cols[2]:
            st.metric(
                "超额收益",
                f"{excess_return:.2%}",
                delta=f"{excess_return:.2%}",
                delta_color="normal" if excess_return >= 0 else "inverse"
            )


def render_metrics_comparison(
    results: dict,
    benchmark_return: float = None
) -> None:
    """
    Render comparison table for multiple backtest results

    Args:
        results: Dictionary of {name: BacktestResult}
        benchmark_return: Optional benchmark return for comparison
    """
    data = []

    for name, result in results.items():
        data.append({
            "策略": name,
            "总收益率": f"{result.total_return:.2%}",
            "年化收益": f"{result.annual_return:.2%}",
            "夏普比率": f"{result.sharpe_ratio:.2f}",
            "最大回撤": f"{result.max_drawdown:.2%}",
            "交易次数": result.total_trades,
            "胜率": f"{result.win_rate:.1%}",
        })

    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True, hide_index=True)
