"""
Stock search component
"""
import streamlit as st
import pandas as pd
from typing import List, Optional
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


@st.cache_data(ttl=3600)
def get_stock_list() -> pd.DataFrame:
    """Get stock list from Tushare"""
    try:
        from quant.data import UnifiedDataSource
        ds = UnifiedDataSource()
        df = ds.get_stock_info()
        return df
    except Exception as e:
        print(f"Failed to get stock list: {e}")
        return pd.DataFrame()


def render_stock_selector(
    key: str = "stock_selector",
    max_selections: int = 10
) -> List[str]:
    """
    Render stock selector with search functionality

    Args:
        key: Unique key for the component
        max_selections: Maximum number of stocks to select

    Returns:
        List of selected stock codes
    """
    st.markdown("**股票搜索**")

    # Search input
    search_query = st.text_input(
        "输入股票代码或名称搜索",
        key=f"{key}_search",
        placeholder="例如: 平安银行 或 000001"
    )

    # Get stock list
    stock_df = get_stock_list()

    if stock_df.empty:
        st.warning("无法加载股票列表，请手动输入股票代码")
        return []

    # Filter based on search
    if search_query:
        # Search by code or name
        mask = (
            stock_df['symbol'].str.contains(search_query, case=False, na=False) |
            stock_df['name'].str.contains(search_query, case=False, na=False)
        )
        filtered_df = stock_df[mask].head(20)
    else:
        filtered_df = stock_df.head(20)

    # Display filtered stocks
    if not filtered_df.empty:
        # Create display strings
        filtered_df['display'] = filtered_df['symbol'] + ' - ' + filtered_df['name']

        selected = st.multiselect(
            f"选择股票 (最多{max_selections}只)",
            options=filtered_df['ts_code'].tolist(),
            format_func=lambda x: f"{stock_df[stock_df['ts_code']==x]['symbol'].iloc[0]} - {stock_df[stock_df['ts_code']==x]['name'].iloc[0]}",
            key=f"{key}_select",
            max_selections=max_selections
        )

        return selected

    return []


def render_stock_pool_selector(
    key: str = "stock_pool"
) -> tuple[str, List[str]]:
    """
    Render stock pool selector

    Returns:
        Tuple of (pool_name, symbols)
    """
    st.markdown("**股票池选择**")

    pool = st.selectbox(
        "选择股票池",
        ["自定义", "沪深300", "中证500", "创业板指", "上证50"],
        key=f"{key}_pool"
    )

    symbols = []

    if pool != "自定义":
        st.info(f"将使用 {pool} 成分股")
        # Pool names for reference
        # These will be populated at runtime
        symbols = []  # Will be fetched when running backtest
    else:
        # Manual input
        manual_input = st.text_area(
            "输入股票代码 (逗号分隔)",
            value="000001.SZ,600519.SH",
            height=80,
            key=f"{key}_manual",
            help="格式: 代码.交易所，如 000001.SZ, 600519.SH"
        )
        symbols = [s.strip() for s in manual_input.split(",") if s.strip()]

    return pool, symbols


def render_stock_info(symbol: str) -> None:
    """Display stock information"""
    try:
        from quant.data import UnifiedDataSource
        ds = UnifiedDataSource()
        df = ds.get_stock_info([symbol])

        if df is not None and not df.empty:
            row = df.iloc[0]

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("股票名称", row['name'])
            with col2:
                st.metric("上市日期", row['list_date'])
            with col3:
                st.metric("行业", row.get('industry', '-'))

    except Exception as e:
        st.warning(f"无法获取股票信息: {e}")
