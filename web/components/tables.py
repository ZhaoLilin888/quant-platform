"""
Table components for displaying data
"""
import streamlit as st
import pandas as pd
from typing import Any, List


def render_trades_table(trades: List[Any], title: str = "交易记录") -> None:
    """
    Render trades history table

    Args:
        trades: List of Trade objects
        title: Table title
    """
    if not trades:
        st.info("没有交易记录")
        return

    trades_data = []
    for trade in trades:
        direction = "买入" if trade.side.value == "buy" else "卖出"
        pnl = ""

        # Calculate P&L if we have position info
        if hasattr(trade, 'pnl'):
            pnl = f"¥{trade.pnl:,.0f}"

        trades_data.append({
            "日期": trade.trade_time.strftime("%Y-%m-%d"),
            "代码": trade.symbol,
            "方向": direction,
            "价格": f"¥{trade.price:.2f}",
            "数量": f"{trade.quantity:,}",
            "金额": f"¥{trade.amount:,.0f}",
            "手续费": f"¥{trade.commission:.2f}",
            "盈亏": pnl
        })

    df = pd.DataFrame(trades_data)

    # Style the direction column
    def color_direction(val):
        if val == "买入":
            return 'color: #00da3c'
        elif val == "卖出":
            return 'color: #ec0000'
        return ''

    styled_df = df.style.applymap(color_direction, subset=['方向'])

    st.dataframe(
        styled_df,
        use_container_width=True,
        hide_index=True,
        height=min(400, 35 + len(df) * 35)
    )


def render_positions_table(portfolio: Any) -> None:
    """
    Render current positions table

    Args:
        portfolio: Portfolio object with positions
    """
    positions = portfolio.positions

    if not positions:
        st.info("当前无持仓")
        return

    positions_data = []
    for symbol, pos in positions.items():
        if pos.quantity > 0:
            positions_data.append({
                "代码": symbol,
                "数量": f"{pos.quantity:,}",
                "成本价": f"¥{pos.avg_cost:.2f}",
                "现价": f"¥{pos.current_price:.2f}",
                "市值": f"¥{pos.market_value:,.0f}",
                "盈亏": f"¥{pos.profit_loss:,.0f}",
                "盈亏%": f"{pos.profit_loss_pct:.2%}"
            })

    if not positions_data:
        st.info("当前无持仓")
        return

    df = pd.DataFrame(positions_data)

    # Style profit/loss
    def color_pnl(val):
        if val.startswith('-'):
            return 'color: #ec0000'
        elif val != '¥0':
            return 'color: #00da3c'
        return ''

    styled_df = df.style.applymap(color_pnl, subset=['盈亏', '盈亏%'])

    st.dataframe(
        styled_df,
        use_container_width=True,
        hide_index=True
    )


def render_trade_statistics(trades: List[Any]) -> None:
    """Render trade statistics summary"""
    if not trades:
        return

    # Calculate statistics
    buy_trades = [t for t in trades if t.side.value == 'buy']
    sell_trades = [t for t in trades if t.side.value == 'sell']

    total_buy_amount = sum(t.amount for t in buy_trades)
    total_sell_amount = sum(t.amount for t in sell_trades)
    total_commission = sum(t.commission for t in trades)

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("买入次数", len(buy_trades))
    with col2:
        st.metric("卖出次数", len(sell_trades))
    with col3:
        st.metric("买入金额", f"¥{total_buy_amount:,.0f}")
    with col4:
        st.metric("卖出金额", f"¥{total_sell_amount:,.0f}")

    col5, col6 = st.columns(2)
    with col5:
        st.metric("总手续费", f"¥{total_commission:,.0f}")
    with col6:
        net_cash_flow = total_sell_amount - total_buy_amount - total_commission
        st.metric("净现金流", f"¥{net_cash_flow:,.0f}")


def render_backtest_history(history: List[dict]) -> None:
    """
    Render backtest history table

    Args:
        history: List of backtest history records
    """
    if not history:
        st.info("暂无回测历史记录")
        return

    df = pd.DataFrame(history)

    # Format columns
    if 'total_return' in df.columns:
        df['总收益率'] = df['total_return'].apply(lambda x: f"{x:.2%}")
    if 'sharpe_ratio' in df.columns:
        df['夏普比率'] = df['sharpe_ratio'].apply(lambda x: f"{x:.2f}")
    if 'max_drawdown' in df.columns:
        df['最大回撤'] = df['max_drawdown'].apply(lambda x: f"{x:.2%}")
    if 'run_time' in df.columns:
        df['运行时间'] = df['run_time']

    # Select display columns
    display_cols = ['策略', '总收益率', '夏普比率', '最大回撤', '运行时间']
    display_cols = [c for c in display_cols if c in df.columns]

    st.dataframe(
        df[display_cols],
        use_container_width=True,
        hide_index=True
    )
