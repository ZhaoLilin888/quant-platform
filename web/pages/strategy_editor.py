"""
Strategy Editor Page

A code editor for creating and editing custom trading strategies.
"""
import streamlit as st
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from web.templates import get_template, get_template_names
from web.utils.strategy_validator import validate_strategy_code, get_code_suggestions, extract_strategy_class_name

# Page config
st.set_page_config(
    page_title="策略编辑器 - Quant Platform",
    page_icon="📝",
    layout="wide"
)

# Strategy save directory
STRATEGY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'saved_strategies')


def ensure_strategy_dir():
    """Ensure strategy directory exists"""
    os.makedirs(STRATEGY_DIR, exist_ok=True)


def get_saved_strategies() -> list:
    """Get list of saved strategies"""
    ensure_strategy_dir()
    strategies = []
    for f in os.listdir(STRATEGY_DIR):
        if f.endswith('.py'):
            strategies.append(f[:-3])
    return sorted(strategies)


def save_strategy(name: str, code: str) -> bool:
    """Save strategy to file"""
    try:
        ensure_strategy_dir()
        filepath = os.path.join(STRATEGY_DIR, f"{name}.py")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(code)
        return True
    except Exception as e:
        st.error(f"保存失败: {e}")
        return False


def load_strategy(name: str) -> str:
    """Load strategy from file"""
    try:
        filepath = os.path.join(STRATEGY_DIR, f"{name}.py")
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except:
        return ""


def delete_strategy(name: str) -> bool:
    """Delete strategy file"""
    try:
        filepath = os.path.join(STRATEGY_DIR, f"{name}.py")
        if os.path.exists(filepath):
            os.remove(filepath)
        return True
    except Exception as e:
        st.error(f"删除失败: {e}")
        return False


def main():
    st.title("📝 策略编辑器")
    st.markdown("创建、编辑和测试自定义交易策略")

    # Main layout
    col_left, col_right = st.columns([1, 3])

    # ===== Left Panel: Templates and Saved Strategies =====
    with col_left:
        st.markdown("### 📚 模板")

        # Template selection
        template_name = st.selectbox(
            "选择模板",
            get_template_names(),
            label_visibility="collapsed"
        )

        if st.button("📄 加载模板", use_container_width=True):
            st.session_state['editor_code'] = get_template(template_name)
            st.session_state['selected_template'] = template_name

        st.markdown("---")

        # Saved strategies
        st.markdown("### 💾 我的策略")
        saved = get_saved_strategies()

        if saved:
            selected_saved = st.selectbox(
                "已保存的策略",
                saved,
                label_visibility="collapsed"
            )

            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                if st.button("📂 加载", use_container_width=True):
                    code = load_strategy(selected_saved)
                    if code:
                        st.session_state['editor_code'] = code
                        st.session_state['loaded_strategy'] = selected_saved

            with col_btn2:
                if st.button("🗑️ 删除", use_container_width=True):
                    if delete_strategy(selected_saved):
                        st.success(f"已删除: {selected_saved}")
                        st.rerun()
        else:
            st.info("暂无保存的策略")

        st.markdown("---")

        # Code snippets
        st.markdown("### 📋 代码片段")
        snippets = get_code_suggestions()
        snippet_name = st.selectbox(
            "选择片段",
            list(snippets.keys()),
            label_visibility="collapsed"
        )

        st.code(snippets[snippet_name], language="python")

        if st.button("📋 复制到剪贴板"):
            st.info("请手动复制上方代码")

    # ===== Right Panel: Code Editor =====
    with col_right:
        st.markdown("### ✏️ 代码编辑器")

        # Initialize editor code
        if 'editor_code' not in st.session_state:
            st.session_state['editor_code'] = get_template("空白模板")

        # Code editor using text_area
        code = st.text_area(
            "策略代码",
            value=st.session_state['editor_code'],
            height=500,
            label_visibility="collapsed"
        )

        # Update session state
        st.session_state['editor_code'] = code

        # Validation results
        st.markdown("---")
        st.markdown("### ✅ 代码验证")

        is_valid, errors = validate_strategy_code(code)

        if is_valid:
            st.success("✅ 代码验证通过")
            class_name = extract_strategy_class_name(code)
            st.info(f"策略类名: **{class_name}**")
        else:
            st.error("❌ 代码验证失败")
            for error in errors:
                st.warning(f"• {error}")

        # Action buttons
        st.markdown("---")
        col1, col2, col3 = st.columns(3)

        with col1:
            # Save strategy
            save_name = st.text_input(
                "策略名称",
                value=extract_strategy_class_name(code),
                key="save_name_input"
            )

        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("💾 保存策略", type="primary", use_container_width=True):
                if is_valid:
                    if save_strategy(save_name, code):
                        st.success(f"已保存: {save_name}")
                else:
                    st.error("请先修复代码错误")

        with col3:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🧪 测试策略", use_container_width=True):
                if is_valid:
                    st.session_state['test_strategy_code'] = code
                    st.session_state['test_strategy_name'] = save_name
                    st.switch_page("pages/backtest.py")
                else:
                    st.error("请先修复代码错误")

    # ===== API Documentation =====
    with st.expander("📖 API 文档", expanded=False):
        st.markdown("""
        ### 策略基类 API

        #### 生命周期钩子
        | 方法 | 说明 |
        |------|------|
        | `on_init(self)` | 策略初始化时调用 |
        | `on_start(self)` | 回测开始时调用 |
        | `on_bar(self, bar)` | 每根K线触发 (必须实现) |
        | `on_end(self)` | 回测结束时调用 |

        #### 交易接口
        | 方法 | 说明 |
        |------|------|
        | `buy(symbol, quantity, limit_price=None)` | 买入 |
        | `sell(symbol, quantity, limit_price=None)` | 卖出 |
        | `close_position(symbol)` | 平仓 |

        #### 数据访问
        | 属性/方法 | 说明 |
        |-----------|------|
        | `self.cash` | 当前现金 |
        | `self.total_value` | 总资产 |
        | `self.history(symbol, length)` | 历史K线列表 |
        | `self.get_position(symbol)` | 获取持仓对象 |

        #### Bar 数据结构
        ```python
        bar.symbol   # 股票代码
        bar.datetime # 时间
        bar.open     # 开盘价
        bar.high     # 最高价
        bar.low      # 最低价
        bar.close    # 收盘价
        bar.volume   # 成交量
        ```

        #### Position 对象
        ```python
        position.quantity      # 持仓数量
        position.avg_cost      # 平均成本
        position.current_price # 当前价格
        position.market_value  # 市值
        position.profit_loss   # 浮动盈亏
        ```
        """)


if __name__ == "__main__":
    main()
