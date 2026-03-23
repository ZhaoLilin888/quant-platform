"""
Tushare data source adapter.
"""
from datetime import date, datetime
from typing import List, Optional
import pandas as pd

from .source import DataSource


class TushareSource(DataSource):
    """
    Tushare data source adapter.

    Requires a Tushare API token.
    Get your token at: https://tushare.pro/
    """

    def __init__(self, token: str):
        """
        Initialize Tushare data source.

        Args:
            token: Tushare API token
        """
        self.token = token
        self._pro = None

    @property
    def pro(self):
        """Lazy initialization of Tushare API client"""
        if self._pro is None:
            import tushare as ts
            ts.set_token(self.token)
            self._pro = ts.pro_api()
        return self._pro

    def get_daily(
        self,
        symbol: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        Get daily bars from Tushare.

        Args:
            symbol: Symbol code (e.g., '000001.SZ', '600000.SH')
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with standardized columns
        """
        try:
            df = self.pro.daily(
                ts_code=symbol,
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d')
            )

            if df is None or df.empty:
                return pd.DataFrame()

            # Rename and standardize columns
            df = df.rename(columns={
                'trade_date': 'datetime',
                'vol': 'volume',
            })

            # Convert date string to datetime
            df['datetime'] = pd.to_datetime(df['trade_date'])

            # Select and order columns
            columns = ['datetime', 'open', 'high', 'low', 'close', 'volume', 'amount']
            df = df[columns]

            # Sort by date
            df = df.sort_values('datetime').reset_index(drop=True)

            return df

        except Exception as e:
            print(f"Tushare error for {symbol}: {e}")
            return pd.DataFrame()

    def get_symbols(self, market: str = '主板') -> List[str]:
        """
        Get list of stock symbols.

        Args:
            market: Market type ('主板', '创业板', '科创板', '北交所')

        Returns:
            List of symbol codes
        """
        try:
            df = self.pro.stock_basic(exchange='', list_status='L')
            return df['ts_code'].tolist()
        except Exception as e:
            print(f"Error fetching symbols: {e}")
            return []

    def get_adj_factor(
        self,
        symbol: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        Get adjustment factor for price correction.

        Args:
            symbol: Symbol code
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with adjustment factors
        """
        try:
            df = self.pro.adj_factor(
                ts_code=symbol,
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d')
            )
            return df
        except Exception as e:
            print(f"Error fetching adj factor: {e}")
            return pd.DataFrame()

    def get_trade_calendar(self, start_date: date, end_date: date) -> List[date]:
        """
        Get trade calendar.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of trading dates
        """
        try:
            df = self.pro.trade_cal(
                exchange='SSE',
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d'),
                is_open='1'
            )
            return [datetime.strptime(d, '%Y%m%d').date() for d in df['cal_date'].tolist()]
        except Exception as e:
            print(f"Error fetching trade calendar: {e}")
            return []
