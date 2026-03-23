"""
测试 Tushare API 接口可用性
验证是否能够获取策略所需的所有数据
"""
import os
import sys
from datetime import date, datetime, timedelta

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

import tushare as ts

# 设置 token
TUSHARE_TOKEN = os.getenv('TUSHARE_TOKEN')
if not TUSHARE_TOKEN:
    print("错误: 未找到 TUSHARE_TOKEN，请检查 .env 文件")
    sys.exit(1)

ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

print("=" * 60)
print("Tushare API 接口测试")
print(f"Token: {TUSHARE_TOKEN[:10]}...")
print("=" * 60)

# 测试日期
test_date = (date.today() - timedelta(days=7)).strftime('%Y%m%d')
test_start = (date.today() - timedelta(days=30)).strftime('%Y%m%d')
test_end = (date.today() - timedelta(days=1)).strftime('%Y%m%d')

results = []

def test_api(name, func, description=""):
    """测试单个 API 接口"""
    try:
        df = func()
        if df is not None and not df.empty:
            results.append((name, "✅ 成功", len(df), description))
            return df
        else:
            results.append((name, "⚠️ 空数据", 0, description))
            return None
    except Exception as e:
        results.append((name, f"❌ 失败", 0, str(e)[:50]))
        return None

print("\n【1. 基础行情数据】")
print("-" * 40)

# 1.1 日线行情
df = test_api("日线行情 daily",
    lambda: pro.daily(ts_code='000001.SZ', start_date=test_start, end_date=test_end),
    "含开盘价、最高价、最低价、收盘价、涨跌停价")
if df is not None:
    print(f"  字段: {list(df.columns)}")
    print(f"  样例: {df.iloc[0].to_dict() if len(df) > 0 else '无数据'}")

# 1.2 指数行情
df = test_api("指数行情 index_daily",
    lambda: pro.index_daily(ts_code='000300.SH', start_date=test_start, end_date=test_end),
    "沪深300指数日线")
if df is not None:
    print(f"  字段: {list(df.columns)}")

print("\n【2. 涨跌停数据】")
print("-" * 40)

# 2.1 涨跌停价格 (包含在 daily 中)
df = test_api("涨跌停价 (daily中的limit字段)",
    lambda: pro.daily(ts_code='000001.SZ', start_date=test_start, end_date=test_end),
    "up_limit, down_limit")
if df is not None and 'up_limit' in df.columns:
    print(f"  涨停价字段: up_limit ✅")
    print(f"  跌停价字段: down_limit ✅")

print("\n【3. 财务数据】")
print("-" * 40)

# 3.1 财务指标
df = test_api("财务指标 fina_indicator",
    lambda: pro.fina_indicator(ts_code='000001.SZ', start_date=test_start, end_date=test_end),
    "ROE/ROA/EPS/净利率等")
if df is not None:
    print(f"  可用字段: {[c for c in df.columns if c in ['roe', 'roa', 'eps', 'netprofit_margin', 'grossprofit_margin', 'or_yoy']]}")

# 3.2 估值数据
df = test_api("估值数据 daily_basic",
    lambda: pro.daily_basic(ts_code='000001.SZ', trade_date=test_date),
    "PE/PB/PS/市值")
if df is not None:
    print(f"  可用字段: {[c for c in df.columns if c in ['pe_ttm', 'pb', 'ps_ttm', 'total_mv', 'circ_mv']]}")

# 3.3 资产负债表
df = test_api("资产负债表 balancesheet",
    lambda: pro.balancesheet(ts_code='000001.SZ', start_date=test_start, end_date=test_end, fields='ts_code,end_date,total_assets,total_liab,total_equity,undistr_porfit'),
    "总资产/总负债/未分配利润")
if df is not None:
    print(f"  字段: {list(df.columns)}")

# 3.4 利润表
df = test_api("利润表 income",
    lambda: pro.income(ts_code='000001.SZ', start_date=test_start, end_date=test_end, fields='ts_code,end_date,revenue,oper_cost,total_profit,n_income'),
    "营收/利润")
if df is not None:
    print(f"  字段: {list(df.columns)}")

print("\n【4. 指数数据】")
print("-" * 40)

# 4.1 指数成分股
df = test_api("指数成分股 index_weight",
    lambda: pro.index_weight(index_code='000300.SH', trade_date=test_date),
    "沪深300成分股")
if df is not None:
    print(f"  成分股数量: {len(df)}")
    print(f"  样例股票: {df['con_code'].head(3).tolist() if len(df) > 0 else '无'}")

# 4.2 创业板指成分股
df = test_api("创业板指成分股",
    lambda: pro.index_weight(index_code='399006.SZ', trade_date=test_date),
    "创业板指成分股")

print("\n【5. 元数据】")
print("-" * 40)

# 5.1 股票列表
df = test_api("股票列表 stock_basic",
    lambda: pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,list_date,industry,market'),
    "含上市日期、行业")
if df is not None:
    print(f"  股票数量: {len(df)}")
    print(f"  字段: {list(df.columns)}")

# 5.2 停牌信息
df = test_api("停牌信息 suspend",
    lambda: pro.suspend(ts_code='000001.SZ', start_date=test_start, end_date=test_end),
    "停牌状态")

# 5.3 ST信息 (通过股票名称判断)
df = test_api("ST状态 (通过stock_basic判断)",
    lambda: pro.stock_basic(exchange='', list_status='L', fields='ts_code,name').head(100),
    "名称含ST/退等标记")

print("\n【6. 交易日历】")
print("-" * 40)

df = test_api("交易日历 trade_cal",
    lambda: pro.trade_cal(exchange='SSE', start_date=test_start, end_date=test_end),
    "交易日历")

print("\n【7. 分钟数据】")
print("-" * 40)

# 分钟数据需要较高积分
df = test_api("分钟数据 stk_mins",
    lambda: pro.stk_mins(ts_code='000001.SZ', start_date=test_start + ' 09:30:00', end_date=test_end + ' 15:00:00', freq='1min'),
    "1分钟K线")

print("\n" + "=" * 60)
print("测试结果汇总")
print("=" * 60)
print(f"{'接口名称':<30} {'状态':<10} {'数据量':<8} 说明")
print("-" * 60)
for name, status, count, desc in results:
    print(f"{name:<30} {status:<10} {count:<8} {desc}")

print("\n" + "=" * 60)
print("积分查询")
print("=" * 60)
try:
    # 查询积分
    user_info = pro.user()
    if user_info is not None and len(user_info) > 0:
        print(f"用户积分: {user_info.iloc[0].get('point', '未知')}")
except Exception as e:
    print(f"无法查询积分: {e}")

print("\n测试完成!")
