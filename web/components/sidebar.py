"""
Sidebar component for navigation and configuration
"""
import streamlit as st
from datetime import date, timedelta
from typing import Dict, Any, List, Optional


def render_sidebar() -> Dict[str, Any]:
    """
    Render sidebar with navigation and configuration options

    Returns:
        Dictionary with all configuration values
    """
    with st.sidebar:
        # Logo and title
        st.markdown("""
        <div style="text-align: center; padding: 10px;">
            <h2 style="color: #1f77b4; margin: 0;">📊 Quant Platform</h2>
            <p style="color: gray; font-size: 12px;">量化回测平台 v0.4.0</p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("---")

        # Navigation
        st.markdown("### 🧭 导航")
        page = st.radio(
            "页面",
            ["🏠 回测", "📝 策略编辑器", "📊 数据预览", "📜 回测历史"],
            label_visibility="collapsed"
        )
        st.markdown("---")

        # Only show config on backtest page
        if "回测" not in page:
            return {"page": page}

        # ============ 数据配置 ============
        st.markdown("### 📡 数据配置")

        # Stock selection
        st.markdown("**股票选择**")
        stock_pool = st.selectbox(
            "股票池",
            ["自定义", "沪深300", "中证500", "创业板指", "上证50"],
            index=0
        )

        if stock_pool == "自定义":
            symbols_input = st.text_area(
                "股票代码 (逗号分隔)",
                value="000001.SZ,600519.SH",
                height=60,
                help="格式: 代码.交易所，如 000001.SZ, 600519.SH"
            )
            symbols = [s.strip() for s in symbols_input.split(",") if s.strip()]
        else:
            symbols = []  # Will be populated from stock pool
            st.info(f"将使用 {stock_pool} 成分股")

        # Date range
        st.markdown("**日期范围**")
        date_preset = st.selectbox(
            "快捷选择",
            ["自定义", "近1个月", "近3个月", "近6个月", "近1年", "近3年"]
        )

        if date_preset == "自定义":
            col1, col2 = st.columns(2)
            with col1:
                start_date = st.date_input("开始", value=date.today() - timedelta(days=365))
            with col2:
                end_date = st.date_input("结束", value=date.today())
        else:
            days_map = {"近1个月": 30, "近3个月": 90, "近6个月": 180, "近1年": 365, "近3年": 1095}
            start_date = date.today() - timedelta(days=days_map[date_preset])
            end_date = date.today()
            st.caption(f"{start_date} ~ {end_date}")

        st.markdown("---")

        # ============ 策略配置 ============
        st.markdown("### 📈 策略配置")

        strategy_name = st.selectbox(
            "选择策略",
            ["双均线策略", "动量策略", "自定义策略..."]
        )

        # Strategy parameters
        strategy_params = {}
        if strategy_name == "双均线策略":
            strategy_params['fast_period'] = st.slider("快线周期", 1, 50, 5)
            strategy_params['slow_period'] = st.slider("慢线周期", 5, 100, 20)
            strategy_params['position_pct'] = st.slider("仓位比例", 0.1, 1.0, 0.9, 0.1)
        elif strategy_name == "动量策略":
            strategy_params['lookback'] = st.slider("回看周期", 5, 60, 20)
            strategy_params['position_pct'] = st.slider("仓位比例", 0.1, 1.0, 0.9, 0.1)

        st.markdown("---")

        # ============ 交易配置 ============
        st.markdown("### 💰 交易配置")

        initial_cash = st.number_input(
            "初始资金",
            min_value=10000,
            max_value=100000000,
            value=1000000,
            step=100000
        )

        col1, col2 = st.columns(2)
        with col1:
            commission = st.number_input(
                "手续费率",
                min_value=0.0,
                max_value=0.01,
                value=0.0003,
                step=0.0001,
                format="%.4f"
            )
        with col2:
            stamp_duty = st.number_input(
                "印花税率",
                min_value=0.0,
                max_value=0.01,
                value=0.001,
                step=0.0001,
                format="%.4f"
            )

        slippage = st.number_input(
            "滑点率",
            min_value=0.0,
            max_value=0.01,
            value=0.0001,
            step=0.0001,
            format="%.4f"
        )

        st.markdown("---")

        # ============ 风控配置 ============
        st.markdown("### 🛡️ 风控配置")

        filter_st = st.checkbox("过滤ST股票", value=True)
        filter_suspend = st.checkbox("过滤停牌股票", value=True)
        filter_limit_up = st.checkbox("涨停不可买入", value=True)
        filter_limit_down = st.checkbox("跌停不可卖出", value=True)

        filter_new = st.number_input(
            "过滤次新股(天)",
            min_value=0,
            max_value=730,
            value=0,
            help="0表示不过滤"
        )

        st.markdown("---")

        # ============ 高级配置 ============
        st.markdown("### ⚙️ 高级配置")

        benchmark = st.selectbox(
            "基准指数",
            ["沪深300", "创业板指", "中证500", "无"]
        )

        st.markdown("---")

        # ============ 运行按钮 ============
        run_button = st.button("🚀 开始回测", type="primary", use_container_width=True)

        return {
            "page": page,
            "stock_pool": stock_pool,
            "symbols": symbols,
            "start_date": start_date,
            "end_date": end_date,
            "strategy_name": strategy_name,
            "strategy_params": strategy_params,
            "initial_cash": initial_cash,
            "commission": commission,
            "stamp_duty": stamp_duty,
            "slippage": slippage,
            "filter_st": filter_st,
            "filter_suspend": filter_suspend,
            "filter_limit_up": filter_limit_up,
            "filter_limit_down": filter_limit_down,
            "filter_new": filter_new,
            "benchmark": benchmark,
            "run_button": run_button,
        }
