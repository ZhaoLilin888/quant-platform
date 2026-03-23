"""
Data source abstraction for the quantitative trading platform.
"""
from abc import ABC, abstractmethod
from datetime import date
from typing import List, Optional
import pandas as pd


class DataSource(ABC):
    """
    Abstract base class for data sources.

    Implement this interface to create custom data sources.
    """

    @abstractmethod
    def get_daily(
        self,
        symbol: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        Get daily bars for a symbol.

        Args:
            symbol: Symbol code
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with columns: datetime, open, high, low, close, volume, amount
        """
        pass

    @abstractmethod
    def get_symbols(self) -> List[str]:
        """
        Get list of available symbols.

        Returns:
            List of symbol codes
        """
        pass

    def get_minute(
        self,
        symbol: str,
        start_date: date,
        end_date: date
    ) -> pd.DataFrame:
        """
        Get minute bars for a symbol (optional).

        Args:
            symbol: Symbol code
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with columns: datetime, open, high, low, close, volume
        """
        raise NotImplementedError("Minute data not supported by this data source")

    def get_realtime(self, symbols: List[str]) -> pd.DataFrame:
        """
        Get real-time quotes (optional).

        Args:
            symbols: List of symbols

        Returns:
            DataFrame with current prices
        """
        raise NotImplementedError("Real-time data not supported by this data source")
