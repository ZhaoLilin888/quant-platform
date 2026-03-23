"""
测试指数成分股获取
"""
import sys
sys.path.insert(0, '/home/dev/quant-platform')

from datetime import date
from quant.data import UnifiedDataSource

print("测试指数成分股获取")
print("=" * 50)

ds = UnifiedDataSource()
test_date = date(2024, 3, 1)

# 测试各指数
indices = [
    ("沪深300", "000300.SH"),
    ("中证500", "000905.SH"),
    ("中证1000", "000852.SH"),
    ("上证50", "000016.SH"),
    ("创业板指", "399006.SZ"),
]

for name, code in indices:
    print(f"\n【{name}】代码: {code}")
    stocks = ds.get_index_stocks(code, test_date)
    print(f"  成分股数量: {len(stocks)}")
    if stocks:
        print(f"  样例: {stocks[:3]}")
    else:
        # 尝试日期范围查询
        print("  尝试日期范围查询...")
        stocks = ds.tushare.get_index_stocks_by_range(code, test_date)
        print(f"  范围查询结果: {len(stocks)}")
