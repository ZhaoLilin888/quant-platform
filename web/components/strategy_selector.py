"""
Strategy selector component
"""
import streamlit as st
from typing import Tuple, Any, Dict


def render_strategy_selector() -> Tuple[str, Dict[str, Any]]:
    """
    Render strategy selection and parameter configuration

    Returns:
        Tuple of (strategy_name, strategy_params)
    """
    st.markdown("### 📈 策略配置")

    # Strategy selection
    strategy_name = st.selectbox(
        "选择策略",
        [
            "双均线策略",
            "动量策略",
            "RSI策略",
            "MACD策略",
            "布林带策略",
            "📁 自定义策略..."
        ]
    )

    # Custom strategy link
    if "自定义" in strategy_name:
        st.info("💡 请先在「策略编辑器」中创建并保存自定义策略")
        if st.button("📝 打开策略编辑器"):
            st.session_state['page'] = '策略编辑器'
            st.rerun()
        return "custom", {}

    st.markdown("---")
    st.markdown("**策略参数**")

    strategy_params = {}

    # Render parameters based on strategy
    if strategy_name == "双均线策略":
        st.markdown(""""
        **策略说明**: 当短期均线上穿长期均线时买入(金叉)，下穿时卖出(死叉)。
        """)
        strategy_params['fast_period'] = st.slider(
            "快线周期",
            min_value=1,
            max_value=50,
            value=5,
            help="短期移动平均线的周期"
        )
        strategy_params['slow_period'] = st.slider(
            "慢线周期",
            min_value=5,
            max_value=100,
            value=20,
            help="长期移动平均线的周期"
        )
        strategy_params['position_pct'] = st.slider(
            "仓位比例",
            min_value=0.1,
            max_value=1.0,
            value=0.9,
            step=0.1,
            help="每次买入使用资金的比例"
        )

    elif strategy_name == "动量策略":
        st.markdown("""
        **策略说明**: 基于价格动量进行交易，动量转正时买入，转负时卖出。
        """)
        strategy_params['lookback'] = st.slider(
            "回看周期",
            min_value=5,
            max_value=60,
            value=20,
            help="计算动量的回看周期"
        )
        strategy_params['position_pct'] = st.slider(
            "仓位比例",
            min_value=0.1,
            max_value=1.0,
            value=0.9,
            step=0.1
        )

    elif strategy_name == "RSI策略":
        st.markdown("""
        **策略说明**: RSI低于超卖线时买入，高于超买线时卖出。
        """)
        strategy_params['period'] = st.slider(
            "RSI周期",
            min_value=5,
            max_value=30,
            value=14
        )
        strategy_params['oversold'] = st.slider(
            "超卖线",
            min_value=10,
            max_value=40,
            value=30
        )
        strategy_params['overbought'] = st.slider(
            "超买线",
            min_value=60,
            max_value=90,
            value=70
        )
        strategy_params['position_pct'] = st.slider(
            "仓位比例",
            min_value=0.1,
            max_value=1.0,
            value=0.9,
            step=0.1
        )

    elif strategy_name == "MACD策略":
        st.markdown("""
        **策略说明**: MACD金叉买入，死叉卖出。
        """)
        strategy_params['fast_period'] = st.slider(
            "快线周期",
            min_value=5,
            max_value=20,
            value=12
        )
        strategy_params['slow_period'] = st.slider(
            "慢线周期",
            min_value=15,
            max_value=40,
            value=26
        )
        strategy_params['signal_period'] = st.slider(
            "信号线周期",
            min_value=5,
            max_value=15,
            value=9
        )
        strategy_params['position_pct'] = st.slider(
            "仓位比例",
            min_value=0.1,
            max_value=1.0,
            value=0.9,
            step=0.1
        )

    elif strategy_name == "布林带策略":
        st.markdown("""
        **策略说明**: 价格触及下轨买入，触及上轨卖出。
        """)
        strategy_params['period'] = st.slider(
            "计算周期",
            min_value=10,
            max_value=30,
            value=20
        )
        strategy_params['std_dev'] = st.slider(
            "标准差倍数",
            min_value=1.0,
            max_value=3.0,
            value=2.0,
            step=0.5
        )
        strategy_params['position_pct'] = st.slider(
            "仓位比例",
            min_value=0.1,
            max_value=1.0,
            value=0.9,
            step=0.1
        )

    return strategy_name, strategy_params


def get_strategy_class(strategy_name: str):
    """Get strategy class by name"""
    from quant.strategy.examples import SMACrossStrategy, MomentumStrategy

    strategies = {
        "双均线策略": SMACrossStrategy,
        "动量策略": MomentumStrategy,
    }

    # TODO: Add more strategies
    # "RSI策略": RSIStrategy,
    # "MACD策略": MACDStrategy,
    # "布林带策略": BollingerStrategy,

    return strategies.get(strategy_name)


def get_saved_strategies() -> list:
    """Get list of saved custom strategies"""
    # TODO: Implement loading from file system
    return []


def load_custom_strategy(strategy_path: str):
    """Load a custom strategy from file"""
    # TODO: Implement loading strategy from file
    pass
