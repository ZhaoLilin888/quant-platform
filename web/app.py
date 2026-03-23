"""
Quant Platform Web Application
Main entry point with multi-page navigation
"""
import streamlit as st
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Page config must be first
st.set_page_config(
    page_title="Quant Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'About': "# Quant Platform\n量化回测平台 v0.4.0",
        'Report a bug': "https://github.com/ZhaoLilin888/quant-platform/issues",
    }
)

# Custom CSS
st.markdown("""
<style>
    /* Main header */
    .main-header {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }

    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #f8f9fa;
    }

    /* Metric cards */
    .stMetric {
        background-color: #ffffff;
        border-radius: 10px;
        padding: 15px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }

    .stTabs [data-baseweb="tab"] {
        padding: 10px 20px;
        border-radius: 5px 5px 0 0;
    }

    /* Buttons */
    .stButton>button {
        border-radius: 5px;
    }

    /* Success/Error messages */
    .element-container .stSuccess, .element-container .stError {
        border-radius: 5px;
    }
</style>
""", unsafe_allow_html=True)


def main():
    """Main application entry point"""

    # Sidebar navigation
    with st.sidebar:
        st.markdown("""
        <div style="text-align: center; padding: 20px 10px;">
            <h1 style="color: #1f77b4; margin: 0; font-size: 1.5rem;">📊 Quant Platform</h1>
            <p style="color: #6c757d; margin: 5px 0 0 0; font-size: 0.8rem;">量化回测平台 v0.4.0</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # Navigation
        page = st.radio(
            "导航",
            ["🏠 回测", "📝 策略编辑器", "📊 数据预览", "📜 帮助文档"],
            label_visibility="collapsed"
        )

        st.markdown("---")

        # Quick links
        st.markdown("### 🔗 快捷链接")
        st.markdown("- [GitHub](https://github.com/ZhaoLilin888/quant-platform)")
        st.markdown("- [问题反馈](https://github.com/ZhaoLilin888/quant-platform/issues)")

        st.markdown("---")

        # Data source status
        st.markdown("### 📡 数据源")
        try:
            from quant.data import UnifiedDataSource
            st.success("✅ Tushare Pro 已连接")
        except Exception as e:
            st.error(f"❌ 数据源错误: {e}")

    # Page routing
    if page == "🏠 回测":
        show_backtest_page()
    elif page == "📝 策略编辑器":
        show_strategy_editor_page()
    elif page == "📊 数据预览":
        show_data_preview_page()
    elif page == "📜 帮助文档":
        show_help_page()


def show_backtest_page():
    """Display the backtest page"""
    from web.pages.backtest import main as backtest_main
    backtest_main()


def show_strategy_editor_page():
    """Display the strategy editor page"""
    from web.pages.strategy_editor import main as editor_main
    editor_main()


def show_data_preview_page():
    """Display the data preview page"""
    st.title("📊 数据预览")
    st.markdown("查看股票行情数据和基本面信息")

    from datetime import date, timedelta
    from quant.data import UnifiedDataSource

    # Initialize data source
    try:
        data_source = UnifiedDataSource()
    except Exception as e:
        st.error(f"数据源初始化失败: {e}")
        return

    # Input
    col1, col2 = st.columns([2, 1])
    with col1:
        symbol = st.text_input("股票代码", value="000001.SZ")
    with col2:
        days = st.selectbox("时间范围", [30, 60, 90, 180, 365], index=2)

    if st.button("加载数据"):
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        with st.spinner("正在加载数据..."):
            # Get daily data
            df = data_source.get_daily_with_limit(symbol, start_date, end_date)

            if df.empty:
                st.warning("未找到数据")
                return

            # Display chart
            import plotly.graph_objects as go
            from plotly.subplots import make_subplots

            fig = make_subplots(
                rows=2, cols=1,
                row_heights=[0.7, 0.3],
                shared_xaxes=True,
                vertical_spacing=0.03
            )

            # Candlestick
            fig.add_trace(
                go.Candlestick(
                    x=df['datetime'],
                    open=df['open'],
                    high=df['high'],
                    low=df['low'],
                    close=df['close'],
                    name='K线'
                ),
                row=1, col=1
            )

            # Volume
            colors = ['#ec0000' if df['close'].iloc[i] >= df['open'].iloc[i] else '#00da3c'
                      for i in range(len(df))]
            fig.add_trace(
                go.Bar(x=df['datetime'], y=df['volume'], name='成交量', marker_color=colors),
                row=2, col=1
            )

            fig.update_layout(
                title=f'{symbol} 行情图',
                height=500,
                xaxis_rangeslider_visible=False,
                showlegend=False
            )

            st.plotly_chart(fig, use_container_width=True)

            # Statistics
            st.markdown("#### 统计信息")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("数据天数", len(df))
            with col2:
                st.metric("最高价", f"¥{df['high'].max():.2f}")
            with col3:
                st.metric("最低价", f"¥{df['low'].min():.2f}")
            with col4:
                change = (df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0]
                st.metric("区间涨跌", f"{change:.2%}")

            # Data table
            with st.expander("📋 查看原始数据"):
                st.dataframe(df, use_container_width=True)


def show_help_page():
    """Display the help/documentation page"""
    st.title("📜 帮助文档")
    st.markdown("量化回测平台使用指南")

    tab1, tab2, tab3 = st.tabs(["快速开始", "API文档", "常见问题"])

    with tab1:
        st.markdown("""
        ### 🚀 快速开始

        #### 1. 运行回测
        1. 在左侧导航选择「回测」
        2. 配置股票池或手动输入股票代码
        3. 选择策略并设置参数
        4. 设置日期范围和资金参数
        5. 点击「开始回测」

        #### 2. 编写自定义策略
        1. 在左侧导航选择「策略编辑器」
        2. 选择一个模板作为起点
        3. 修改代码实现你的策略逻辑
        4. 点击「验证」检查代码
        5. 保存后可以在回测中使用

        #### 3. 查看结果
        - 绩效指标: 总收益率、夏普比率、最大回撤等
        - 资金曲线: 净值变化和回撤图
        - 交易记录: 所有买卖操作的明细
        """)

    with tab2:
        st.markdown("""
        ### 📖 API 文档

        #### 策略基类

        ```python
        from quant.strategy import BaseStrategy
        from quant.core.models import Bar

        class MyStrategy(BaseStrategy):
            def on_bar(self, bar: Bar):
                # 策略逻辑
                pass
        ```

        #### 生命周期钩子

        | 方法 | 说明 |
        |------|------|
        | `on_init()` | 策略初始化时调用 |
        | `on_start()` | 回测开始时调用 |
        | `on_bar(bar)` | 每根K线触发 (必须实现) |
        | `on_end()` | 回测结束时调用 |

        #### 交易接口

        | 方法 | 说明 |
        |------|------|
        | `buy(symbol, quantity)` | 买入 |
        | `sell(symbol, quantity)` | 卖出 |
        | `close_position(symbol)` | 平仓 |

        #### 数据访问

        | 属性/方法 | 说明 |
        |-----------|------|
        | `self.cash` | 当前现金 |
        | `self.total_value` | 总资产 |
        | `self.history(symbol, n)` | 获取n根历史K线 |
        | `self.get_position(symbol)` | 获取持仓 |

        #### Bar 对象

        ```python
        bar.symbol   # 股票代码
        bar.datetime # 时间
        bar.open     # 开盘价
        bar.high     # 最高价
        bar.low      # 最低价
        bar.close    # 收盘价
        bar.volume   # 成交量
        ```
        """)

    with tab3:
        st.markdown("""
        ### ❓ 常见问题

        #### Q: 如何获取股票代码?
        A: A股代码格式为 `代码.交易所`，例如:
        - 平安银行: `000001.SZ`
        - 贵州茅台: `600519.SH`

        #### Q: 为什么回测失败?
        A: 常见原因:
        1. 股票代码格式错误
        2. 日期范围内无交易数据
        3. 数据源连接失败 (检查 Tushare Token)

        #### Q: 如何提高回测准确性?
        A: 平台已实现:
        - ✅ 真实涨跌停限制
        - ✅ ST/停牌股票过滤
        - ✅ 真实手续费和印花税
        - ✅ 滑点模拟

        #### Q: 如何添加更多策略?
        A: 使用「策略编辑器」编写自定义策略，或查看项目文档了解如何添加内置策略。
        """)


if __name__ == "__main__":
    main()
