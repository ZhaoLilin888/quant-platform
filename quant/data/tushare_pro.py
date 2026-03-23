"""
Tushare Pro 数据源 - 扩展版
支持财务数据、估值数据、指数数据等
"""
import os
from typing import List, Optional, Tuple
from datetime import date, datetime
import pandas as pd
import numpy as np
from dotenv import load_dotenv

load_dotenv()

from .source import DataSource


class TushareProSource(DataSource):
    """
    Tushare Pro 数据源 - 完整版

    支持:
    - 日线/分钟行情
    - 涨跌停价格
    - 财务指标
    - 估值数据
    - 指数数据
    - 股票元数据
    - 停牌/ST状态
    """

    def __init__(self, token: str = None):
        """
        初始化 Tushare Pro 数据源

        Args:
            token: Tushare API Token，不传则从环境变量读取
        """
        self.token = token or os.getenv('TUSHARE_TOKEN')
        if not self.token:
            raise ValueError("请提供 Tushare Token 或设置 TUSHARE_TOKEN 环境变量")

        self._pro = None

    @property
    def pro(self):
        """懒加载 Tushare API 客户端"""
        if self._pro is None:
            import tushare as ts
            ts.set_token(self.token)
            self._pro = ts.pro_api()
        return self._pro

    # ==================== 行情数据 ====================

    def get_daily(
        self,
        symbol: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        获取日线行情

        Args:
            symbol: 股票代码 (如 '000001.SZ')
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            DataFrame: datetime, open, high, low, close, volume, amount
        """
        try:
            df = self.pro.daily(
                ts_code=symbol,
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d')
            )

            if df is None or df.empty:
                return pd.DataFrame()

            df = df.rename(columns={
                'trade_date': 'datetime',
                'vol': 'volume'
            })
            df['datetime'] = pd.to_datetime(df['datetime'])
            df = df.sort_values('datetime').reset_index(drop=True)

            columns = ['datetime', 'open', 'high', 'low', 'close', 'volume', 'amount']
            return df[[c for c in columns if c in df.columns]]

        except Exception as e:
            print(f"获取日线数据失败 {symbol}: {e}")
            return pd.DataFrame()

    def get_daily_with_limit(
        self,
        symbol: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        获取日线行情 (含涨跌停价格)

        Returns:
            DataFrame: 包含 up_limit, down_limit 字段
        """
        try:
            # 获取行情
            df_daily = self.pro.daily(
                ts_code=symbol,
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d')
            )

            # 获取涨跌停价格
            df_limit = self.pro.stk_limit(
                ts_code=symbol,
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d')
            )

            if df_daily is None or df_daily.empty:
                return pd.DataFrame()

            df = df_daily.rename(columns={
                'trade_date': 'datetime',
                'vol': 'volume'
            })

            # 合并涨跌停价格
            if df_limit is not None and not df_limit.empty:
                df_limit = df_limit.rename(columns={'trade_date': 'datetime'})
                df = df.merge(df_limit[['datetime', 'up_limit', 'down_limit']],
                             on='datetime', how='left')

            df['datetime'] = pd.to_datetime(df['datetime'])
            df = df.sort_values('datetime').reset_index(drop=True)

            return df

        except Exception as e:
            print(f"获取日线数据失败 {symbol}: {e}")
            return pd.DataFrame()

    def get_minute(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
        freq: str = '1min'
    ) -> pd.DataFrame:
        """
        获取分钟行情

        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            freq: 频率 ('1min', '5min', '15min', '30min', '60min')
        """
        try:
            df = self.pro.stk_mins(
                ts_code=symbol,
                start_date=start_date.strftime('%Y%m%d') + ' 09:30:00',
                end_date=end_date.strftime('%Y%m%d') + ' 15:00:00',
                freq=freq
            )

            if df is None or df.empty:
                return pd.DataFrame()

            df = df.rename(columns={'vol': 'volume'})
            df['datetime'] = pd.to_datetime(df['trade_time'])
            df = df.sort_values('datetime').reset_index(drop=True)

            return df

        except Exception as e:
            print(f"获取分钟数据失败 {symbol}: {e}")
            return pd.DataFrame()

    def get_limit_price(
        self,
        symbol: str,
        trade_date: date
    ) -> Tuple[Optional[float], Optional[float]]:
        """
        获取涨跌停价格

        Returns:
            (涨停价, 跌停价)
        """
        try:
            df = self.pro.stk_limit(
                ts_code=symbol,
                trade_date=trade_date.strftime('%Y%m%d')
            )
            if df is not None and not df.empty:
                return df.iloc[0]['up_limit'], df.iloc[0]['down_limit']
            return None, None
        except:
            return None, None

    # ==================== 财务数据 ====================

    def get_financial_indicator(
        self,
        symbols: List[str],
        period: str = None,
        fields: List[str] = None
    ) -> pd.DataFrame:
        """
        获取财务指标

        Args:
            symbols: 股票代码列表
            period: 报告期 (如 '20231231')
            fields: 需要的字段列表

        常用字段:
            - roe: 净资产收益率
            - roa: 总资产收益率
            - eps: 每股收益
            - netprofit_margin: 销售净利率
            - grossprofit_margin: 销售毛利率
            - or_yoy: 营业收入同比增长率
            - op_yoy: 营业利润同比增长率
        """
        try:
            ts_codes = ','.join(symbols) if isinstance(symbols, list) else symbols

            params = {'ts_code': ts_codes}
            if period:
                params['period'] = period

            df = self.pro.fina_indicator(**params)

            if df is None or df.empty:
                return pd.DataFrame()

            if fields:
                all_fields = ['ts_code', 'end_date', 'ann_date'] + fields
                df = df[[c for c in all_fields if c in df.columns]]

            return df

        except Exception as e:
            print(f"获取财务指标失败: {e}")
            return pd.DataFrame()

    def get_valuation(
        self,
        symbols: List[str],
        trade_date: date = None,
        fields: List[str] = None
    ) -> pd.DataFrame:
        """
        获取估值数据

        Args:
            symbols: 股票代码列表
            trade_date: 交易日期
            fields: 需要的字段

        常用字段:
            - pe_ttm: 市盈率TTM
            - pb: 市净率
            - ps_ttm: 市销率TTM
            - pcf_ttm: 市现率TTM
            - total_mv: 总市值(万元)
            - circ_mv: 流通市值(万元)
        """
        try:
            ts_codes = ','.join(symbols) if isinstance(symbols, list) else symbols

            params = {'ts_code': ts_codes}
            if trade_date:
                params['trade_date'] = trade_date.strftime('%Y%m%d')

            df = self.pro.daily_basic(**params)

            if df is None or df.empty:
                return pd.DataFrame()

            if fields:
                all_fields = ['ts_code', 'trade_date'] + fields
                df = df[[c for c in all_fields if c in df.columns]]

            return df

        except Exception as e:
            print(f"获取估值数据失败: {e}")
            return pd.DataFrame()

    def get_balance_sheet(
        self,
        symbols: List[str],
        period: str = None,
        fields: List[str] = None
    ) -> pd.DataFrame:
        """
        获取资产负债表数据

        常用字段:
            - total_assets: 总资产
            - total_liab: 总负债
            - total_equity: 所有者权益
            - undistr_porfit: 未分配利润
        """
        try:
            ts_codes = ','.join(symbols) if isinstance(symbols, list) else symbols

            params = {'ts_code': ts_codes}
            if period:
                params['period'] = period

            df = self.pro.balancesheet(**params)

            if df is None or df.empty:
                return pd.DataFrame()

            if fields:
                all_fields = ['ts_code', 'end_date', 'report_type'] + fields
                df = df[[c for c in all_fields if c in df.columns]]

            return df

        except Exception as e:
            print(f"获取资产负债表失败: {e}")
            return pd.DataFrame()

    # ==================== 指数数据 ====================

    def get_index_daily(
        self,
        index_code: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        获取指数日线行情

        Args:
            index_code: 指数代码 (如 '000300.SH' 沪深300, '399006.SZ' 创业板指)
        """
        try:
            df = self.pro.index_daily(
                ts_code=index_code,
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d')
            )

            if df is None or df.empty:
                return pd.DataFrame()

            df = df.rename(columns={'trade_date': 'datetime', 'vol': 'volume'})
            df['datetime'] = pd.to_datetime(df['datetime'])
            df = df.sort_values('datetime').reset_index(drop=True)

            return df

        except Exception as e:
            print(f"获取指数数据失败 {index_code}: {e}")
            return pd.DataFrame()

    def get_index_stocks(
        self,
        index_code: str,
        trade_date: date
    ) -> List[str]:
        """
        获取指数成分股

        Args:
            index_code: 指数代码
            trade_date: 交易日期

        Returns:
            成分股代码列表

        Note:
            部分指数可能无法通过 index_weight 获取，会尝试备用方案
        """
        # 方案1: 使用 index_weight 接口
        try:
            df = self.pro.index_weight(
                index_code=index_code,
                trade_date=trade_date.strftime('%Y%m%d')
            )

            if df is not None and not df.empty:
                return df['con_code'].tolist()
        except Exception as e:
            print(f"index_weight 查询失败 {index_code}: {e}")

        # 方案2: 使用日期范围查询
        try:
            from datetime import timedelta
            start = trade_date - timedelta(days=30)
            df = self.pro.index_weight(
                index_code=index_code,
                start_date=start.strftime('%Y%m%d'),
                end_date=trade_date.strftime('%Y%m%d')
            )

            if df is not None and not df.empty:
                # 取最近的成分股列表
                latest_date = df['trade_date'].max()
                return df[df['trade_date'] == latest_date]['con_code'].tolist()
        except Exception as e:
            print(f"index_weight 范围查询失败 {index_code}: {e}")

        # 方案3: 使用市值筛选作为替代
        return self._get_index_stocks_by_market_cap(index_code, trade_date)

    def _get_index_stocks_by_market_cap(
        self,
        index_code: str,
        trade_date: date
    ) -> List[str]:
        """
        通过市值筛选获取模拟的指数成分股

        用于 index_weight 接口无法获取的情况
        """
        try:
            # 获取当日全市场估值数据
            df = self.pro.daily_basic(
                trade_date=trade_date.strftime('%Y%m%d'),
                fields='ts_code,total_mv,circ_mv'
            )

            if df is None or df.empty:
                return []

            # 过滤掉科创版、北交所、ST
            df = df[~df['ts_code'].str.startswith(('688', '8', '4', '9'))]

            # 按市值排序
            df = df.sort_values('total_mv', ascending=False)

            # 根据指数类型筛选
            index_map = {
                '000300.SH': (0, 300),      # 沪深300: 前300
                '000905.SH': (300, 800),     # 中证500: 301-800
                '000852.SH': (800, 1800),    # 中证1000: 801-1800
                '000016.SH': (0, 50),        # 上证50: 前50
                '399006.SZ': None,           # 创业板指: 用小市值替代
            }

            range_config = index_map.get(index_code)

            if range_config is None:
                # 创业板指等: 使用小市值股票
                df = df.sort_values('total_mv')
                return df['ts_code'].head(100).tolist()

            start_idx, end_idx = range_config
            return df['ts_code'].iloc[start_idx:end_idx].tolist()

        except Exception as e:
            print(f"市值筛选失败 {index_code}: {e}")
            return []

    def get_index_list(self, market: str = 'SSE') -> pd.DataFrame:
        """
        获取指数列表

        Args:
            market: 市场 ('SSE' 上交所, 'SZSE' 深交所)
        """
        try:
            return self.pro.index_basic(market=market)
        except Exception as e:
            print(f"获取指数列表失败: {e}")
            return pd.DataFrame()

    # ==================== 元数据 ====================

    def get_stock_info(self, symbols: List[str] = None) -> pd.DataFrame:
        """
        获取股票基本信息

        Returns:
            DataFrame with columns: ts_code, symbol, name, list_date, industry, market
        """
        try:
            params = {'exchange': '', 'list_status': 'L',
                     'fields': 'ts_code,symbol,name,list_date,industry,market'}
            if symbols:
                params['ts_code'] = ','.join(symbols)

            return self.pro.stock_basic(**params)
        except Exception as e:
            print(f"获取股票信息失败: {e}")
            return pd.DataFrame()

    def is_st(self, symbol: str, date: date = None) -> bool:
        """
        判断是否为ST股票

        Args:
            symbol: 股票代码
            date: 日期 (可选)
        """
        try:
            df = self.pro.stock_basic(ts_code=symbol, fields='ts_code,name')
            if df is not None and not df.empty:
                name = df.iloc[0]['name']
                return 'ST' in name or '*' in name or '退' in name
            return False
        except:
            return False

    def is_suspended(self, symbol: str, trade_date: date) -> bool:
        """
        判断是否停牌
        """
        try:
            df = self.pro.suspend(
                ts_code=symbol,
                trade_date=trade_date.strftime('%Y%m%d')
            )
            return df is not None and not df.empty
        except:
            return False

    def get_suspended_stocks(self, trade_date: date) -> List[str]:
        """获取某日停牌股票列表"""
        try:
            df = self.pro.suspend(trade_date=trade_date.strftime('%Y%m%d'))
            if df is not None and not df.empty:
                return df['ts_code'].tolist()
            return []
        except:
            return []

    def get_trade_calendar(
        self,
        start_date: date,
        end_date: date
    ) -> List[date]:
        """获取交易日历"""
        try:
            df = self.pro.trade_cal(
                exchange='SSE',
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d'),
                is_open='1'
            )
            if df is not None and not df.empty:
                return [datetime.strptime(d, '%Y%m%d').date() for d in df['cal_date'].tolist()]
            return []
        except:
            return []

    def get_symbols(self) -> List[str]:
        """获取全部股票代码"""
        df = self.get_stock_info()
        if df is not None and not df.empty:
            return df['ts_code'].tolist()
        return []

    # ==================== 辅助方法 ====================

    def get_small_cap_stocks(
        self,
        trade_date: date,
        top_n: int = 100
    ) -> List[str]:
        """
        获取小市值股票 (替代创业板指成分股)

        Args:
            trade_date: 交易日期
            top_n: 返回数量
        """
        try:
            # 获取全部A股估值数据
            df = self.pro.daily_basic(
                trade_date=trade_date.strftime('%Y%m%d'),
                fields='ts_code,total_mv,circ_mv'
            )

            if df is None or df.empty:
                return []

            # 过滤掉科创版、北交所
            df = df[~df['ts_code'].str.startswith(('688', '8', '4'))]

            # 按市值排序，取最小的
            df = df.sort_values('total_mv').head(top_n)

            return df['ts_code'].tolist()

        except Exception as e:
            print(f"获取小市值股票失败: {e}")
            return []

    def query_fundamentals(
        self,
        conditions: dict,
        symbols: List[str] = None,
        trade_date: date = None,
        order_by: str = None,
        limit: int = None
    ) -> pd.DataFrame:
        """
        通用财务数据查询 (类似聚宽的 get_fundamentals)

        Args:
            conditions: 筛选条件 {'field': ('>', value), ...}
            symbols: 股票池
            trade_date: 交易日期
            order_by: 排序字段
            limit: 返回数量

        Example:
            query_fundamentals(
                conditions={
                    'pe_ttm': ('<', 30),
                    'roe': ('>', 0.1)
                },
                symbols=['000001.SZ', '600519.SH'],
                trade_date=date(2024, 3, 1),
                order_by='total_mv',
                limit=10
            )
        """
        try:
            # 获取估值数据
            df_val = self.get_valuation(symbols, trade_date)
            if df_val.empty:
                return pd.DataFrame()

            # 获取财务指标 (最新一期)
            df_fin = self.get_financial_indicator(symbols)
            if df_fin.empty:
                return df_val

            # 取每只股票最新一期数据
            df_fin = df_fin.sort_values('end_date').groupby('ts_code').last().reset_index()

            # 合并数据
            df = df_val.merge(df_fin, on='ts_code', how='left')

            # 应用筛选条件
            for field, (op, value) in conditions.items():
                if field not in df.columns:
                    continue
                if op == '>':
                    df = df[df[field] > value]
                elif op == '<':
                    df = df[df[field] < value]
                elif op == '>=':
                    df = df[df[field] >= value]
                elif op == '<=':
                    df = df[df[field] <= value]
                elif op == '==':
                    df = df[df[field] == value]
                elif op == 'between':
                    df = df[(df[field] >= value[0]) & (df[field] <= value[1])]

            # 排序
            if order_by and order_by in df.columns:
                df = df.sort_values(order_by)

            # 限制数量
            if limit:
                df = df.head(limit)

            return df

        except Exception as e:
            print(f"财务数据查询失败: {e}")
            return pd.DataFrame()
