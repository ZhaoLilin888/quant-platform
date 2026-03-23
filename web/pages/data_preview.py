"""
Data preview page
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from datetime import date, timedelta
from quant.data import AkshareSource, TushareSource


def main():
    st.set_page_config(page_title="数据预览", page_icon="📊", layout="wide")

    st.title("📊 数据预览")

    # Sidebar
    with st.sidebar:
        st.header("数据源设置")
        data_source_type = st.radio("选择数据源", ["Akshare", "Tushare"])

        tushare_token = None
        if data_source_type == "Tushare":
            tushare_token = st.text_input("Tushare Token", type="password")

        st.markdown("---")

        symbol = st.text_input("股票代码", value="000001")
        start_date = st.date_input("开始日期", value=date.today() - timedelta(days=90))
        end_date = st.date_input("结束日期", value=date.today())

        if st.button("加载数据", type="primary"):
            st.session_state['load_data'] = True

    # Main content
    if st.session_state.get('load_data'):
        with st.spinner("正在加载数据..."):
            try:
                if data_source_type == "Akshare":
                    source = AkshareSource()
                else:
                    if not tushare_token:
                        st.error("请输入 Tushare Token")
                        return
                    source = TushareSource(token=tushare_token)

                df = source.get_daily(symbol, start_date, end_date)

                if df.empty:
                    st.warning("未找到数据，请检查股票代码和日期范围")
                    return

                st.session_state['price_data'] = df

            except Exception as e:
                st.error(f"加载数据失败: {e}")
                return

    if 'price_data' in st.session_state:
        df = st.session_state['price_data']

        # Price chart
        st.subheader(f"📈 {symbol} 价格走势")

        fig = go.Figure()

        fig.add_trace(
            go.Candlestick(
                x=df['datetime'],
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='K线'
            )
        )

        fig.update_layout(
            height=500,
            xaxis_rangeslider_visible=False,
            margin=dict(l=0, r=0, t=0, b=0)
        )

        st.plotly_chart(fig, use_container_width=True)

        # Data table
        st.subheader("📋 数据明细")

        # Format display
        display_df = df.copy()
        display_df['datetime'] = display_df['datetime'].dt.strftime('%Y-%m-%d')
        display_df = display_df.round(2)

        st.dataframe(display_df, use_container_width=True, hide_index=True)

        # Statistics
        st.subheader("📊 统计信息")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("数据条数", len(df))

        with col2:
            st.metric("最高价", f"¥{df['high'].max():.2f}")

        with col3:
            st.metric("最低价", f"¥{df['low'].min():.2f}")

        with col4:
            pct_change = (df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0]
            st.metric("区间涨跌", f"{pct_change:.2%}")

    else:
        st.info("请在左侧设置参数并点击 '加载数据'")


if __name__ == "__main__":
    main()
