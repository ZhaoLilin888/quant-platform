"""
测试指数成分股接口
"""
import os
from dotenv import load_dotenv
load_dotenv()

import tushare as ts

TUSHARE_TOKEN = os.getenv('TUSHARE_TOKEN')
ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

print("测试指数成分股接口...")
print("=" * 50)

# 尝试不同的日期和指数代码
test_dates = ['20240315', '20240301', '20231201', '20230601']
index_codes = ['000300.SH', '399006.SZ', '000905.SH', '399005.SZ']

for index_code in index_codes:
    for test_date in test_dates:
        try:
            df = pro.index_weight(index_code=index_code, trade_date=test_date)
            if df is not None and not df.empty:
                print(f"✅ {index_code} @ {test_date}: {len(df)} 只成分股")
                print(f"   样例: {df['con_code'].head(3).tolist()}")
                break
            else:
                print(f"⚠️ {index_code} @ {test_date}: 空数据")
        except Exception as e:
            print(f"❌ {index_code} @ {test_date}: {e}")

# 尝试使用 start_date 和 end_date
print("\n使用日期范围查询...")
try:
    df = pro.index_weight(index_code='000300.SH', start_date='20231201', end_date='20231231')
    if df is not None and not df.empty:
        print(f"✅ 日期范围查询成功: {len(df)} 条记录")
        print(f"   日期数: {df['trade_date'].nunique()}")
except Exception as e:
    print(f"❌ 失败: {e}")

# 尝试获取指数基本信息
print("\n获取指数基本信息...")
try:
    df = pro.index_basic(market='SSE')  # 上交所指数
    if df is not None and not df.empty:
        print(f"✅ 上交所指数列表: {len(df)} 个")
        # 查找沪深300
        hs300 = df[df['ts_code'] == '000300.SH']
        if not hs300.empty:
            print(f"   沪深300: {hs300.iloc[0]['name']}")

    df2 = pro.index_basic(market='SZSE')  # 深交所指数
    if df2 is not None and not df2.empty:
        print(f"✅ 深交所指数列表: {len(df2)} 个")
except Exception as e:
    print(f"❌ 失败: {e}")
