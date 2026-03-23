"""
Data package for the quantitative trading platform.
"""
from .source import DataSource
from .tushare import TushareSource
from .akshare import AkshareSource

__all__ = ['DataSource', 'TushareSource', 'AkshareSource']
