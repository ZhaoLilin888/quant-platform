"""
Akshare data source adapter (free alternative).
"""
from datetime import date, datetime
from typing import List
import pandas as pd

from .source import DataSource


class AkshareSource(DataSource):
    """
    Akshare data source adapter.

    Free and open-source data source.
    No API token required.
    """

    def __init__(self):
        """Initialize Akshare data source"""
        self._ak = None

    @property
    def ak(self):
        """Lazy import of akshare"""
        if self._ak is None:
            import akshare as ak
            self._ak = ak
        return self._ak

    def get_daily(
        self,
        symbol: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        Get daily bars from Akshare.

        Args:
            symbol: Symbol code (e.g., '000001', '600000')
                    Note: Without exchange suffix for Akshare
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with standardized columns
        """
        try:
            # Remove exchange suffix if present
            code = symbol.split('.')[0]

            df = self.ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d'),
                adjust=""  # No adjustment; use "qfq" for forward adjustment
            )

            if df is None or df.empty:
                return pd.DataFrame()

            # Rename columns
            df = df.rename(columns={
                '日期': 'datetime',
                '开盘': 'open',
                '最高': 'high',
                '最低': 'low',
                '收盘': 'close',
                '成交量': 'volume',
                '成交额': 'amount',
                '换手率': 'turnover',
                '涨跌幅': 'pct_change',
            })

            # Convert datetime
            df['datetime'] = pd.to_datetime(df['datetime'])

            # Select columns
            columns = ['datetime', 'open', 'high', 'low', 'close', 'volume', 'amount']
            df = df[[c for c in columns if c in df.columns]]

            # Sort by date
            df = df.sort_values('datetime').reset_index(drop=True)

            return df

        except Exception as e:
            print(f"Akshare error for {symbol}: {e}")
            return pd.DataFrame()

    def get_symbols(self) -> List[str]:
        """
        Get list of A-share stock symbols.

        Returns:
            List of symbol codes
        """
        try:
            df = self.ak.stock_zh_a_spot_em()
            return df['代码'].tolist()
        except Exception as e:
            print(f"Error fetching symbols: {e}")
            return []

    def get_realtime(self, symbols: List[str] = None) -> pd.DataFrame:
        """
        Get real-time quotes.

        Args:
            symbols: Optional list of symbols to filter

        Returns:
            DataFrame with real-time data
        """
        try:
            df = self.ak.stock_zh_a_spot_em()
            if symbols:
                df = df[df['代码'].isin([s.split('.')[0] for s in symbols])]
            return df
        except Exception as e:
            print(f"Error fetching realtime data: {e}")
            return pd.DataFrame()

    def get_index_daily(
        self,
        symbol: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        Get index daily data.

        Args:
            symbol: Index code (e.g., 'sh000001' for 上证指数)
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with index data
        """
        try:
            df = self.ak.stock_zh_index_daily(symbol=symbol)

            if df is None or df.empty:
                return pd.DataFrame()

            # Rename columns
            df = df.rename(columns={
                'date': 'datetime',
            })

            # Filter by date range
            df['datetime'] = pd.to_datetime(df['datetime'])
            df = df[
                (df['datetime'] >= pd.Timestamp(start_date)) &
                (df['datetime'] <= pd.Timestamp(end_date))
            ]

            return df.sort_values('datetime').reset_index(drop=True)

        except Exception as e:
            print(f"Akshare index error for {symbol}: {e}")
            return pd.DataFrame()
