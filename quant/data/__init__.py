"""
Data package for the quantitative trading platform.
"""
from .source import DataSource
from .tushare import TushareSource
from .akshare import AkshareSource
from .tushare_pro import TushareProSource
from .unified import UnifiedDataSource

__all__ = [
    'DataSource',
    'TushareSource',
    'AkshareSource',
    'TushareProSource',
    'UnifiedDataSource',
]
