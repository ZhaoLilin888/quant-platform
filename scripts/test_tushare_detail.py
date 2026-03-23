"""
Tushare API 详细测试 - 解决之前发现的问题
"""
import os
from datetime import date, timedelta
from dotenv import load_dotenv
load_dotenv()

import tushare as ts

TUSHARE_TOKEN = os.getenv('TUSHARE_TOKEN')
ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

print("=" * 60)
print("Tushare API 详细测试")
print("=" * 60)

# 使用更早的日期测试
test_date = '20240315'  # 使用一个确定的交易日
test_date2 = '20240301'

print("\n【1. 涨跌停价格测试 - stk_limit 接口】")
print("-" * 40)
try:
    df = pro.stk_limit(ts_code='000001.SZ', start_date='20240301', end_date='20240315')
    if df is not None and not df.empty:
        print(f"✅ stk_limit 成功，数据量: {len(df)}")
        print(f"字段: {list(df.columns)}")
        print(f"样例: {df.iloc[0].to_dict()}")
    else:
        print("⚠️ 空数据")
except Exception as e:
    print(f"❌ 失败: {e}")

print("\n【2. 财务指标测试 - 使用财报日期】")
print("-" * 40)
try:
    # 财务数据使用报告期
    df = pro.fina_indicator(ts_code='000001.SZ', period='20231231')
    if df is not None and not df.empty:
        print(f"✅ fina_indicator 成功，数据量: {len(df)}")
        # 检查关键字段
        key_fields = ['roe', 'roa', 'eps', 'netprofit_margin', 'grossprofit_margin', 'or_yoy', 'op_yoy']
        available = [f for f in key_fields if f in df.columns]
        print(f"可用字段: {available}")
        if available:
            print(f"样例数据: {df[available].iloc[0].to_dict()}")
    else:
        print("⚠️ 空数据")
except Exception as e:
    print(f"❌ 失败: {e}")

print("\n【3. 指数成分股测试 - 使用更早日期】")
print("-" * 40)
try:
    # 沪深300
    df = pro.index_weight(index_code='000300.SH', trade_date='20240315')
    if df is not None and not df.empty:
        print(f"✅ 沪深300成分股 成功，数量: {len(df)}")
        print(f"样例股票: {df['con_code'].head(5).tolist()}")
    else:
        print("⚠️ 空数据")
except Exception as e:
    print(f"❌ 失败: {e}")

try:
    # 创业板指
    df = pro.index_weight(index_code='399006.SZ', trade_date='20240315')
    if df is not None and not df.empty:
        print(f"✅ 创业板指成分股 成功，数量: {len(df)}")
    else:
        print("⚠️ 空数据")
except Exception as e:
    print(f"❌ 失败: {e}")

print("\n【4. 批量财务指标测试】")
print("-" * 40)
try:
    # 批量获取多只股票的财务指标
    symbols = ['000001.SZ', '600519.SH', '600036.SH']
    df = pro.fina_indicator(ts_code=','.join(symbols), period='20231231')
    if df is not None and not df.empty:
        print(f"✅ 批量财务指标 成功，数据量: {len(df)}")
        print(f"股票数: {df['ts_code'].nunique()}")
except Exception as e:
    print(f"❌ 失败: {e}")

print("\n【5. 批量估值数据测试】")
print("-" * 40)
try:
    df = pro.daily_basic(ts_code='000001.SZ,600519.SH,600036.SH', trade_date='20240315')
    if df is not None and not df.empty:
        print(f"✅ 批量估值数据 成功，数据量: {len(df)}")
        print(f"字段: {[c for c in df.columns if c in ['ts_code', 'pe_ttm', 'pb', 'ps_ttm', 'total_mv', 'circ_mv']]}")
except Exception as e:
    print(f"❌ 失败: {e}")

print("\n【6. 获取多只股票最近财报】")
print("-" * 40)
try:
    # 获取最近一期的财报
    df = pro.fina_indicator(ts_code='000001.SZ', start_date='20230101', end_date='20240331')
    if df is not None and not df.empty:
        print(f"✅ 财务指标(时间范围) 成功，数据量: {len(df)}")
        print(f"报告期: {df['end_date'].unique().tolist()}")
except Exception as e:
    print(f"❌ 失败: {e}")

print("\n【7. ROIC 计算 - 需要的数据】")
print("-" * 40)
try:
    # ROIC = 息前税后经营利润 / 投入资本
    # 需要财务数据计算
    df_income = pro.income(ts_code='000001.SZ', period='20231231', fields='ts_code,end_date,revenue,n_income')
    df_balance = pro.balancesheet(ts_code='000001.SZ', period='20231231',
                                   fields='ts_code,end_date,total_assets,total_liab,total_equity')
    print(f"利润表: {df_income.iloc[0].to_dict() if df_income is not None and len(df_income) > 0 else '无'}")
    print(f"资产负债表: {df_balance.iloc[0].to_dict() if df_balance is not None and len(df_balance) > 0 else '无'}")
except Exception as e:
    print(f"❌ 失败: {e}")

print("\n测试完成!")
