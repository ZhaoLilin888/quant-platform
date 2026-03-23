"""
统一数据源接口
整合 Tushare Pro 和 Akshare，提供统一的数据访问层
"""
import os
from typing import List, Optional, Tuple
from datetime import date, datetime
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

from .source import DataSource
from .tushare_pro import TushareProSource


class UnifiedDataSource(DataSource):
    """
    统一数据源 - 支持复杂量化策略所需的所有数据

    数据来源:
    - Tushare Pro (主数据源): 财务数据、估值数据、指数数据等
    - 本地缓存: 提高性能，减少API调用

    支持数据类型:
    - 日线/分钟行情
    - 涨跌停价格
    - 财务指标 (ROE/ROA/EPS等)
    - 估值数据 (PE/PB/PS/市值)
    - 指数数据 (行情/成分股)
    - 股票元数据 (上市日期/行业/ST/停牌)
    """

    def __init__(self, tushare_token: str = None, cache_dir: str = None):
        """
        初始化统一数据源

        Args:
            tushare_token: Tushare API Token，不传则从环境变量读取
            cache_dir: 缓存目录，不传则不使用缓存
        """
        self.tushare = TushareProSource(tushare_token)
        self.cache_dir = cache_dir
        self._cache = {}

    # ==================== 行情数据 ====================

    def get_daily(
        self,
        symbol: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """获取日线行情"""
        return self.tushare.get_daily(symbol, start_date, end_date)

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
        return self.tushare.get_daily_with_limit(symbol, start_date, end_date)

    def get_minute(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
        freq: str = '1min'
    ) -> pd.DataFrame:
        """获取分钟行情"""
        return self.tushare.get_minute(symbol, start_date, end_date, freq)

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
        return self.tushare.get_limit_price(symbol, trade_date)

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
            fields: 字段列表

        常用字段:
            roe, roa, eps, netprofit_margin, grossprofit_margin,
            or_yoy, op_yoy, debt_to_assets
        """
        return self.tushare.get_financial_indicator(symbols, period, fields)

    def get_valuation(
        self,
        symbols: List[str],
        trade_date: date = None,
        fields: List[str] = None
    ) -> pd.DataFrame:
        """
        获取估值数据

        常用字段:
            pe_ttm, pb, ps_ttm, pcf_ttm, total_mv, circ_mv
        """
        return self.tushare.get_valuation(symbols, trade_date, fields)

    def get_balance_sheet(
        self,
        symbols: List[str],
        period: str = None,
        fields: List[str] = None
    ) -> pd.DataFrame:
        """
        获取资产负债表数据

        常用字段:
            total_assets, total_liab, total_equity, undistr_porfit
        """
        return self.tushare.get_balance_sheet(symbols, period, fields)

    # ==================== 指数数据 ====================

    def get_index_daily(
        self,
        index_code: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        获取指数日线行情

        常用指数:
            - '000300.SH': 沪深300
            - '399006.SZ': 创业板指
            - '000905.SH': 中证500
            - '000852.SH': 中证1000
            - '000016.SH': 上证50
        """
        return self.tushare.get_index_daily(index_code, start_date, end_date)

    def get_index_stocks(
        self,
        index_code: str,
        trade_date: date
    ) -> List[str]:
        """
        获取指数成分股

        Note:
            部分指数可能无法获取成分股，此时返回空列表
        """
        return self.tushare.get_index_stocks(index_code, trade_date)

    def get_hs300_stocks(self, trade_date: date) -> List[str]:
        """获取沪深300成分股"""
        return self.get_index_stocks('000300.SH', trade_date)

    def get_small_cap_stocks(
        self,
        trade_date: date,
        top_n: int = 100
    ) -> List[str]:
        """
        获取小市值股票 (可作为创业板指替代)

        筛选逻辑:
        - 排除科创版、北交所
        - 按总市值升序排列
        - 取前 top_n 只
        """
        return self.tushare.get_small_cap_stocks(trade_date, top_n)

    # ==================== 元数据 ====================

    def get_stock_info(self, symbols: List[str] = None) -> pd.DataFrame:
        """获取股票基本信息"""
        return self.tushare.get_stock_info(symbols)

    def is_st(self, symbol: str, date: date = None) -> bool:
        """判断是否ST"""
        return self.tushare.is_st(symbol, date)

    def is_suspended(self, symbol: str, trade_date: date) -> bool:
        """判断是否停牌"""
        return self.tushare.is_suspended(symbol, trade_date)

    def get_suspended_stocks(self, trade_date: date) -> List[str]:
        """获取某日停牌股票列表"""
        return self.tushare.get_suspended_stocks(trade_date)

    def get_trade_calendar(
        self,
        start_date: date,
        end_date: date
    ) -> List[date]:
        """获取交易日历"""
        return self.tushare.get_trade_calendar(start_date, end_date)

    def get_symbols(self) -> List[str]:
        """获取全部股票代码"""
        return self.tushare.get_symbols()

    # ==================== 高级查询 ====================

    def query_fundamentals(
        self,
        conditions: dict,
        symbols: List[str] = None,
        trade_date: date = None,
        order_by: str = None,
        limit: int = None
    ) -> pd.DataFrame:
        """
        通用财务数据查询

        Args:
            conditions: 筛选条件
            symbols: 股票池
            trade_date: 交易日期
            order_by: 排序字段
            limit: 返回数量

        Example:
            # 筛选低估值高质量股票
            df = data_source.query_fundamentals(
                conditions={
                    'pe_ttm': ('<', 30),
                    'pb': ('<', 5),
                    'roe': ('>', 0.15),
                    'total_mv': ('>', 1000000),  # 市值>100亿
                },
                trade_date=date(2024, 3, 1),
                order_by='total_mv',
                limit=20
            )
        """
        return self.tushare.query_fundamentals(
            conditions, symbols, trade_date, order_by, limit
        )

    # ==================== 策略辅助方法 ====================

    def filter_stocks(
        self,
        symbols: List[str],
        trade_date: date,
        filter_st: bool = True,
        filter_suspend: bool = True,
        filter_limit_up: bool = False,
        filter_limit_down: bool = False,
        filter_new: int = 0
    ) -> List[str]:
        """
        股票过滤器

        Args:
            symbols: 原始股票列表
            trade_date: 交易日期
            filter_st: 过滤ST股票
            filter_suspend: 过滤停牌股票
            filter_limit_up: 过滤涨停股票
            filter_limit_down: 过滤跌停股票
            filter_new: 过滤上市不足N天的股票

        Returns:
            过滤后的股票列表
        """
        result = symbols.copy()

        # 过滤ST
        if filter_st:
            result = [s for s in result if not self.is_st(s, trade_date)]

        # 过滤停牌
        if filter_suspend:
            suspended = set(self.get_suspended_stocks(trade_date))
            result = [s for s in result if s not in suspended]

        # 过滤涨跌停
        if filter_limit_up or filter_limit_down:
            for symbol in result[:]:
                up, down = self.get_limit_price(symbol, trade_date)
                if up and down:
                    # 需要当日收盘价判断
                    df = self.get_daily(symbol, trade_date, trade_date)
                    if not df.empty:
                        close = df.iloc[0]['close']
                        if filter_limit_up and close >= up * 0.99:
                            result.remove(symbol)
                        elif filter_limit_down and close <= down * 1.01:
                            result.remove(symbol)

        # 过滤次新股
        if filter_new > 0:
            stock_info = self.get_stock_info(result)
            if not stock_info.empty:
                cutoff = pd.Timestamp(trade_date - pd.Timedelta(days=filter_new))
                stock_info['list_date'] = pd.to_datetime(stock_info['list_date'])
                valid = stock_info[stock_info['list_date'] < cutoff]['ts_code'].tolist()
                result = [s for s in result if s in valid]

        return result

    def get_stock_pool(
        self,
        pool_type: str,
        trade_date: date
    ) -> List[str]:
        """
        获取股票池

        Args:
            pool_type: 股票池类型
                - 'hs300': 沪深300成分股
                - 'zz500': 中证500成分股
                - 'small_cap': 小市值股票
                - 'all': 全A股
            trade_date: 交易日期

        Returns:
            股票代码列表
        """
        if pool_type == 'hs300':
            return self.get_hs300_stocks(trade_date)
        elif pool_type == 'zz500':
            return self.get_index_stocks('000905.SH', trade_date)
        elif pool_type == 'small_cap':
            return self.get_small_cap_stocks(trade_date, top_n=200)
        elif pool_type == 'all':
            return self.get_symbols()
        else:
            return []
