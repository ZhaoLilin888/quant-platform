"""
测试统一数据源
"""
import sys
sys.path.insert(0, '/home/dev/quant-platform')

from datetime import date, timedelta
from quant.data import UnifiedDataSource

print("=" * 60)
print("统一数据源测试")
print("=" * 60)

# 初始化数据源 (从 .env 读取 token)
data_source = UnifiedDataSource()

# 测试日期
test_date = date(2024, 3, 15)
start_date = date(2024, 3, 1)
end_date = date(2024, 3, 15)

print("\n【1. 日线行情测试】")
print("-" * 40)
df = data_source.get_daily('000001.SZ', start_date, end_date)
print(f"日线数据: {len(df)} 条")
if not df.empty:
    print(df.head(3))

print("\n【2. 涨跌停价格测试】")
print("-" * 40)
up, down = data_source.get_limit_price('000001.SZ', test_date)
print(f"涨停价: {up}, 跌停价: {down}")

print("\n【3. 财务指标测试】")
print("-" * 40)
df = data_source.get_financial_indicator(['000001.SZ', '600519.SH'], fields=['roe', 'eps', 'netprofit_margin'])
print(f"财务数据: {len(df)} 条")
if not df.empty:
    print(df[['ts_code', 'end_date', 'roe', 'eps', 'netprofit_margin']].head())

print("\n【4. 估值数据测试】")
print("-" * 40)
df = data_source.get_valuation(['000001.SZ', '600519.SH'], test_date)
print(f"估值数据: {len(df)} 条")
if not df.empty:
    print(df[['ts_code', 'trade_date', 'pe_ttm', 'pb', 'total_mv']].head())

print("\n【5. 指数数据测试】")
print("-" * 40)
# 沪深300行情
df = data_source.get_index_daily('000300.SH', start_date, end_date)
print(f"沪深300行情: {len(df)} 条")

# 沪深300成分股
stocks = data_source.get_hs300_stocks(test_date)
print(f"沪深300成分股: {len(stocks)} 只")
print(f"样例: {stocks[:5]}")

print("\n【6. 小市值股票测试】")
print("-" * 40)
stocks = data_source.get_small_cap_stocks(test_date, top_n=20)
print(f"小市值股票: {len(stocks)} 只")
print(f"样例: {stocks[:5]}")

print("\n【7. 股票信息测试】")
print("-" * 40)
df = data_source.get_stock_info(['000001.SZ', '600519.SH'])
print(df)

print("\n【8. ST/停牌测试】")
print("-" * 40)
is_st = data_source.is_st('000001.SZ')
print(f"000001.SZ 是否ST: {is_st}")

suspended = data_source.get_suspended_stocks(test_date)
print(f"{test_date} 停牌股票数: {len(suspended)}")

print("\n【9. 高级查询测试】")
print("-" * 40)
# 查询低估值高质量股票
df = data_source.query_fundamentals(
    conditions={
        'pe_ttm': ('<', 30),
        'pb': ('<', 5),
        'total_mv': ('>', 500000),  # 市值 > 50亿
    },
    trade_date=test_date,
    order_by='total_mv',
    limit=10
)
print(f"筛选结果: {len(df)} 条")
if not df.empty:
    print(df[['ts_code', 'pe_ttm', 'pb', 'total_mv']].head())

print("\n【10. 股票过滤测试】")
print("-" * 40)
all_stocks = data_source.get_symbols()[:100]
filtered = data_source.filter_stocks(
    all_stocks,
    test_date,
    filter_st=True,
    filter_suspend=True,
    filter_new=365
)
print(f"原始股票数: {len(all_stocks)}")
print(f"过滤后股票数: {len(filtered)}")

print("\n测试完成!")
