"""
Quant Platform Web Application
Main entry point for Streamlit UI
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import date, datetime, timedelta
from quant import BacktestEngine, BaseStrategy
from quant.data import AkshareSource, TushareSource
from quant.strategy.examples import SMACrossStrategy, MomentumStrategy
from quant.analysis import BacktestReport


# Page config
st.set_page_config(
    page_title="Quant Platform",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    .positive { color: #00c853; }
    .negative { color: #ff1744; }
</style>
""", unsafe_allow_html=True)


def get_strategy_class(strategy_name: str):
    """Get strategy class by name"""
    strategies = {
        "双均线策略": SMACrossStrategy,
        "动量策略": MomentumStrategy,
    }
    return strategies.get(strategy_name)


def get_strategy_params(strategy_name: str):
    """Get strategy parameters config"""
    params = {
        "双均线策略": [
            {"name": "fast_period", "label": "快线周期", "type": "int", "default": 5, "min": 1, "max": 50},
            {"name": "slow_period", "label": "慢线周期", "type": "int", "default": 20, "min": 5, "max": 100},
            {"name": "position_pct", "label": "仓位比例", "type": "float", "default": 0.9, "min": 0.1, "max": 1.0},
        ],
        "动量策略": [
            {"name": "lookback", "label": "回看周期", "type": "int", "default": 20, "min": 5, "max": 60},
            {"name": "position_pct", "label": "仓位比例", "type": "float", "default": 0.9, "min": 0.1, "max": 1.0},
        ],
    }
    return params.get(strategy_name, [])


def render_sidebar():
    """Render sidebar with configuration options"""
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/96/stock-market.png", width=80)
        st.title("📊 量化回测平台")
        st.markdown("---")

        # Data source selection
        st.subheader("📡 数据源")
        data_source = st.radio(
            "选择数据源",
            ["Akshare (免费)", "Tushare (需要Token)"],
            index=0
        )

        tushare_token = None
        if "Tushare" in data_source:
            tushare_token = st.text_input("Tushare Token", type="password")

        st.markdown("---")

        # Strategy selection
        st.subheader("📈 策略配置")
        strategy_name = st.selectbox(
            "选择策略",
            ["双均线策略", "动量策略"]
        )

        # Strategy parameters
        st.markdown("**策略参数**")
        strategy_params = {}
        for param in get_strategy_params(strategy_name):
            if param["type"] == "int":
                strategy_params[param["name"]] = st.slider(
                    param["label"],
                    min_value=param["min"],
                    max_value=param["max"],
                    value=param["default"]
                )
            elif param["type"] == "float":
                strategy_params[param["name"]] = st.slider(
                    param["label"],
                    min_value=float(param["min"]),
                    max_value=float(param["max"]),
                    value=float(param["default"]),
                    step=0.1
                )

        st.markdown("---")

        # Stock symbols
        st.subheader("🎯 标的设置")
        symbols_input = st.text_input(
            "股票代码 (逗号分隔)",
            value="000001,600519",
            help="例如: 000001,600519,600036"
        )
        symbols = [s.strip() for s in symbols_input.split(",") if s.strip()]

        st.markdown("---")

        # Date range
        st.subheader("📅 回测区间")
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input(
                "开始日期",
                value=date.today() - timedelta(days=365)
            )
        with col2:
            end_date = st.date_input(
                "结束日期",
                value=date.today()
            )

        st.markdown("---")

        # Capital settings
        st.subheader("💰 资金设置")
        initial_cash = st.number_input(
            "初始资金",
            min_value=10000,
            max_value=100000000,
            value=1000000,
            step=100000
        )

        commission = st.number_input(
            "手续费率",
            min_value=0.0,
            max_value=0.01,
            value=0.0003,
            step=0.0001,
            format="%.4f",
            help="默认万三 (0.0003)"
        )

        st.markdown("---")

        # Run button
        run_button = st.button("🚀 开始回测", type="primary", use_container_width=True)

        return {
            "data_source": data_source,
            "tushare_token": tushare_token,
            "strategy_name": strategy_name,
            "strategy_params": strategy_params,
            "symbols": symbols,
            "start_date": start_date,
            "end_date": end_date,
            "initial_cash": initial_cash,
            "commission": commission,
            "run_button": run_button,
        }


def render_metrics(result):
    """Render performance metrics"""
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "总收益率",
            f"{result.total_return:.2%}",
            delta=f"{result.total_return:.2%}"
        )

    with col2:
        st.metric(
            "年化收益率",
            f"{result.annual_return:.2%}",
            delta=f"{result.annual_return:.2%}"
        )

    with col3:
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


def render_portfolio_chart(result):
    """Render portfolio value chart with drawdown"""
    df = result.portfolio_history

    # Calculate drawdown
    cummax = df['total_value'].cummax()
    drawdown = (df['total_value'] - cummax) / cummax * 100

    fig = make_subplots(
        rows=2, cols=1,
        row_heights=[0.7, 0.3],
        shared_xaxes=True,
        vertical_spacing=0.03,
        subplot_titles=('资金曲线', '回撤')
    )

    # Portfolio value
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df['total_value'],
            mode='lines',
            name='组合价值',
            line=dict(color='#1f77b4', width=2),
            fill='tozeroy',
            fillcolor='rgba(31, 119, 180, 0.1)'
        ),
        row=1, col=1
    )

    # Initial cash line
    fig.add_hline(
        y=df['total_value'].iloc[0],
        line_dash="dash",
        line_color="gray",
        annotation_text="初始资金",
        row=1, col=1
    )

    # Drawdown
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=drawdown,
            mode='lines',
            name='回撤',
            line=dict(color='#ff7f0e', width=1),
            fill='tozeroy',
            fillcolor='rgba(255, 127, 14, 0.3)'
        ),
        row=2, col=1
    )

    fig.update_layout(
        height=500,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=0, r=0, t=30, b=0)
    )

    fig.update_xaxes(title_text="日期", row=2, col=1)
    fig.update_yaxes(title_text="价值 (¥)", row=1, col=1)
    fig.update_yaxes(title_text="回撤 (%)", row=2, col=1)

    st.plotly_chart(fig, use_container_width=True)


def render_daily_returns_chart(result):
    """Render daily returns histogram"""
    returns = result.daily_returns * 100

    fig = go.Figure()

    fig.add_trace(
        go.Histogram(
            x=returns,
            nbinsx=50,
            name='日收益率',
            marker_color='#2ca02c',
            opacity=0.7
        )
    )

    fig.update_layout(
        title='日收益率分布',
        xaxis_title='日收益率 (%)',
        yaxis_title='频数',
        height=300,
        margin=dict(l=0, r=0, t=40, b=0)
    )

    st.plotly_chart(fig, use_container_width=True)


def render_trades_table(result):
    """Render trades history table"""
    if not result.trades:
        st.info("没有交易记录")
        return

    trades_data = []
    for trade in result.trades:
        trades_data.append({
            "时间": trade.trade_time.strftime("%Y-%m-%d"),
            "代码": trade.symbol,
            "方向": "买入" if trade.side.value == "buy" else "卖出",
            "价格": f"¥{trade.price:.2f}",
            "数量": trade.quantity,
            "金额": f"¥{trade.amount:,.0f}",
            "手续费": f"¥{trade.commission:.2f}",
        })

    df = pd.DataFrame(trades_data)

    st.subheader("📋 交易记录")
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        height=300
    )


def render_price_chart_with_signals(result, symbol):
    """Render price chart with buy/sell signals"""
    # This would require storing bar data in the result
    # For now, show a placeholder
    st.info(f"价格图表功能将在后续版本中实现 (标的: {symbol})")


def main():
    """Main application"""
    # Render sidebar and get config
    config = render_sidebar()

    # Main content
    st.markdown('<p class="main-header">📈 量化回测平台</p>', unsafe_allow_html=True)
    st.markdown("欢迎使用量化回测平台，请在左侧配置回测参数。")

    if config["run_button"]:
        # Validate inputs
        if not config["symbols"]:
            st.error("请输入至少一个股票代码")
            return

        if config["start_date"] >= config["end_date"]:
            st.error("开始日期必须早于结束日期")
            return

        # Initialize data source
        with st.spinner("正在初始化数据源..."):
            if "Akshare" in config["data_source"]:
                data_source = AkshareSource()
            else:
                if not config["tushare_token"]:
                    st.error("请输入 Tushare Token")
                    return
                data_source = TushareSource(token=config["tushare_token"])

        # Initialize engine
        engine = BacktestEngine(
            data_source=data_source,
            initial_cash=config["initial_cash"],
            commission=config["commission"],
        )

        # Get strategy
        strategy_class = get_strategy_class(config["strategy_name"])

        # Run backtest
        progress_bar = st.progress(0)
        status_text = st.empty()

        try:
            status_text.text("正在加载数据...")
            progress_bar.progress(20)

            status_text.text("正在执行回测...")
            progress_bar.progress(50)

            result = engine.run(
                strategy=strategy_class,
                symbols=config["symbols"],
                start_date=config["start_date"],
                end_date=config["end_date"],
                **config["strategy_params"]
            )

            progress_bar.progress(100)
            status_text.text("回测完成!")

            # Store result in session state
            st.session_state['result'] = result

        except Exception as e:
            st.error(f"回测执行失败: {str(e)}")
            st.exception(e)
            return

        finally:
            progress_bar.empty()
            status_text.empty()

    # Display results if available
    if 'result' in st.session_state:
        result = st.session_state['result']

        st.markdown("---")
        st.header("📊 回测结果")

        # Metrics
        render_metrics(result)

        # Charts
        tab1, tab2, tab3 = st.tabs(["资金曲线", "收益分布", "交易记录"])

        with tab1:
            render_portfolio_chart(result)

        with tab2:
            render_daily_returns_chart(result)

        with tab3:
            render_trades_table(result)

        # Download report
        st.markdown("---")
        col1, col2 = st.columns(2)

        with col1:
            if st.button("📥 下载HTML报告"):
                report = BacktestReport(result)
                report.to_html("backtest_report.html")
                with open("backtest_report.html", "r") as f:
                    st.download_button(
                        "下载报告",
                        f,
                        file_name=f"backtest_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                        mime="text/html"
                    )

        with col2:
            if st.button("📥 下载CSV数据"):
                csv = result.portfolio_history.to_csv()
                st.download_button(
                    "下载CSV",
                    csv,
                    file_name=f"backtest_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )


if __name__ == "__main__":
    main()
