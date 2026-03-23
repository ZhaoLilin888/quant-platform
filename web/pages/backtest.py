"""
Backtest Page - Main backtest functionality
"""
import streamlit as st
import pandas as pd
import sys
import os
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from quant import BacktestEngine, BacktestConfig
from quant.data import UnifiedDataSource
from quant.strategy.examples import SMACrossStrategy, MomentumStrategy
from quant.core.models import Bar

from web.components.metrics import render_metrics, render_extended_metrics
from web.components.charts import (
    render_portfolio_chart, render_kline_with_signals,
    render_monthly_returns, render_daily_returns_chart, render_rolling_sharpe
)
from web.components.tables import render_trades_table, render_trade_statistics

# Page config
st.set_page_config(
    page_title="回测 - Quant Platform",
    page_icon="🏠",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .stMetric {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 15px;
        border: 1px solid #e9ecef;
    }
</style>
""", unsafe_allow_html=True)


def get_stock_pool_symbols(pool_name: str, trade_date: date, data_source) -> list:
    """Get stock symbols for a given pool"""
    if pool_name == "沪深300":
        return data_source.get_hs300_stocks(trade_date)
    elif pool_name == "中证500":
        return data_source.get_index_stocks('000905.SH', trade_date)
    elif pool_name == "创业板指":
        return data_source.get_small_cap_stocks(trade_date, top_n=100)
    elif pool_name == "上证50":
        return data_source.get_index_stocks('000016.SH', trade_date)
    return []


def get_strategy_class(strategy_name: str):
    """Get strategy class by name"""
    strategies = {
        "双均线策略": SMACrossStrategy,
        "动量策略": MomentumStrategy,
    }
    return strategies.get(strategy_name, SMACrossStrategy)


def get_strategy_params_ui(strategy_name: str) -> dict:
    """Render strategy parameters UI and return params"""
    params = {}

    if strategy_name == "双均线策略":
        params['fast_period'] = st.slider("快线周期", 1, 50, 5)
        params['slow_period'] = st.slider("慢线周期", 5, 100, 20)
        params['position_pct'] = st.slider("仓位比例", 0.1, 1.0, 0.9, 0.1)
    elif strategy_name == "动量策略":
        params['lookback'] = st.slider("回看周期", 5, 60, 20)
        params['position_pct'] = st.slider("仓位比例", 0.1, 1.0, 0.9, 0.1)

    return params


def main():
    st.title("🚀 回测")
    st.markdown("配置参数并运行策略回测")

    # ===== Sidebar Configuration =====
    with st.sidebar:
        st.markdown("### ⚙️ 回测配置")

        # Data configuration
        st.markdown("#### 📡 数据配置")

        stock_pool = st.selectbox(
            "股票池",
            ["自定义", "沪深300", "中证500", "创业板指", "上证50"]
        )

        if stock_pool == "自定义":
            symbols_input = st.text_area(
                "股票代码",
                value="000001.SZ,600519.SH",
                height=60,
                help="格式: 代码.交易所，逗号分隔"
            )
            symbols = [s.strip() for s in symbols_input.split(",") if s.strip()]
        else:
            symbols = []
            st.info(f"将使用 {stock_pool} 成分股")

        # Date range
        date_preset = st.selectbox(
            "日期范围",
            ["近1年", "近3个月", "近6个月", "近3年", "自定义"]
        )

        if date_preset == "自定义":
            col1, col2 = st.columns(2)
            with col1:
                start_date = st.date_input("开始", value=date(2024, 1, 1))
            with col2:
                end_date = st.date_input("结束", value=date(2024, 12, 31))
        else:
            days_map = {"近3个月": 90, "近6个月": 180, "近1年": 365, "近3年": 1095}
            start_date = date.today() - timedelta(days=days_map[date_preset])
            end_date = date.today() - timedelta(days=1)  # Exclude today

        st.markdown("---")

        # Strategy configuration
        st.markdown("#### 📈 策略配置")

        strategy_name = st.selectbox(
            "选择策略",
            ["双均线策略", "动量策略"]
        )

        strategy_params = get_strategy_params_ui(strategy_name)

        st.markdown("---")

        # Trading configuration
        st.markdown("#### 💰 交易配置")

        initial_cash = st.number_input(
            "初始资金",
            min_value=10000,
            max_value=100000000,
            value=1000000,
            step=100000
        )

        col1, col2 = st.columns(2)
        with col1:
            commission = st.number_input("手续费", 0.0, 0.01, 0.0003, 0.0001, format="%.4f")
        with col2:
            stamp_duty = st.number_input("印花税", 0.0, 0.01, 0.001, 0.0001, format="%.4f")

        slippage = st.number_input("滑点", 0.0, 0.01, 0.0001, 0.0001, format="%.4f")

        st.markdown("---")

        # Risk control
        st.markdown("#### 🛡️ 风控配置")

        filter_st = st.checkbox("过滤ST", True)
        filter_suspend = st.checkbox("过滤停牌", True)
        filter_limit_up = st.checkbox("涨停不买", True)
        filter_limit_down = st.checkbox("跌停不卖", True)
        filter_new = st.number_input("过滤次新(天)", 0, 730, 0)

        st.markdown("---")

        # Advanced
        st.markdown("#### ⚙️ 高级配置")
        benchmark = st.selectbox("基准", ["沪深300", "创业板指", "无"])

        st.markdown("---")

        # Run button
        run_button = st.button("🚀 开始回测", type="primary", use_container_width=True)

    # ===== Main Content =====
    if run_button:
        # Validate inputs
        if stock_pool == "自定义" and not symbols:
            st.error("请输入股票代码")
            return

        if start_date >= end_date:
            st.error("开始日期必须早于结束日期")
            return

        # Initialize data source
        try:
            data_source = UnifiedDataSource()
        except Exception as e:
            st.error(f"数据源初始化失败: {e}")
            return

        # Get stock pool if needed
        if stock_pool != "自定义":
            with st.spinner(f"正在获取 {stock_pool} 成分股..."):
                symbols = get_stock_pool_symbols(stock_pool, start_date, data_source)
                if not symbols:
                    st.error(f"无法获取 {stock_pool} 成分股")
                    return
                st.info(f"已获取 {len(symbols)} 只股票")

        # Configure backtest
        config = BacktestConfig(
            initial_cash=initial_cash,
            commission=commission,
            stamp_duty=stamp_duty,
            slippage=slippage,
            filter_st=filter_st,
            filter_suspend=filter_suspend,
            filter_limit_up=filter_limit_up,
            filter_limit_down=filter_limit_down,
            filter_new=filter_new,
        )

        # Get strategy
        strategy_class = get_strategy_class(strategy_name)

        # Create engine
        engine = BacktestEngine(data_source=data_source, config=config)

        # Run backtest
        progress_bar = st.progress(0, text="准备中...")
        status = st.empty()

        try:
            status.info("正在加载数据...")
            progress_bar.progress(20)

            status.info("正在运行回测...")

            result = engine.run(
                strategy=strategy_class,
                symbols=symbols,
                start_date=start_date,
                end_date=end_date,
                **strategy_params
            )

            progress_bar.progress(100, text="完成!")
            status.success("回测完成!")

            # Save result
            st.session_state['backtest_result'] = result
            st.session_state['backtest_config'] = {
                'strategy': strategy_name,
                'symbols': symbols,
                'start_date': start_date,
                'end_date': end_date,
            }

        except Exception as e:
            progress_bar.empty()
            status.error(f"回测失败: {e}")
            import traceback
            st.code(traceback.format_exc())
            return

    # ===== Display Results =====
    if 'backtest_result' in st.session_state:
        result = st.session_state['backtest_result']

        st.markdown("---")
        st.header("📊 回测结果")

        # Performance metrics
        render_extended_metrics(result)

        # Charts
        st.markdown("---")

        tab1, tab2, tab3, tab4 = st.tabs([
            "📈 资金曲线", "📊 收益分析", "📅 月度收益", "📋 交易记录"
        ])

        with tab1:
            render_portfolio_chart(result)

            # Rolling Sharpe
            st.markdown("#### 滚动夏普比率")
            render_rolling_sharpe(result, window=20)

        with tab2:
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("#### 日收益率分布")
                render_daily_returns_chart(result)

            with col2:
                st.markdown("#### 交易统计")
                render_trade_statistics(result.trades)

        with tab3:
            render_monthly_returns(result)

        with tab4:
            render_trades_table(result.trades)

        # Export
        st.markdown("---")
        st.markdown("### 📥 导出报告")

        col1, col2, col3 = st.columns(3)

        with col1:
            csv = result.portfolio_history.to_csv()
            st.download_button(
                "📊 下载CSV",
                csv,
                file_name=f"backtest_{date.today()}.csv",
                mime="text/csv"
            )

        with col2:
            import json
            summary = {
                'total_return': result.total_return,
                'annual_return': result.annual_return,
                'sharpe_ratio': result.sharpe_ratio,
                'max_drawdown': result.max_drawdown,
                'total_trades': result.total_trades,
                'win_rate': result.win_rate,
            }
            st.download_button(
                "📋 下载JSON",
                json.dumps(summary, indent=2),
                file_name=f"backtest_summary_{date.today()}.json",
                mime="application/json"
            )

        with col3:
            if st.button("🔄 重新回测"):
                del st.session_state['backtest_result']
                st.rerun()


if __name__ == "__main__":
    main()
