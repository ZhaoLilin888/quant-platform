# Quant Platform

一个轻量级的量化交易回测平台，支持在线数据源和灵活的策略定义。

## 特性

- 🚀 简洁的策略接口，易于扩展
- 📊 支持多种在线数据源 (Tushare, Akshare)
- 📈 完整的绩效分析报告
- 🔧 灵活的回测参数配置
- 🌐 Web UI 可视化界面

## 快速开始

### 安装

```bash
# 克隆仓库
git clone https://github.com/ZhaoLilin888/quant-platform.git
cd quant-platform

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -e . streamlit plotly
```

### 启动 Web 界面

```bash
# Linux/Mac
chmod +x run_web.sh
./run_web.sh

# Windows
run_web.bat

# 或直接运行
streamlit run web/app.py
```

然后在浏览器打开 http://localhost:8501

## 使用方法

### 1. Web 界面使用

1. 在左侧选择数据源（Akshare 免费，Tushare 需要 Token）
2. 选择策略并配置参数
3. 输入股票代码（逗号分隔）
4. 选择回测日期范围
5. 点击 "开始回测"

### 2. 代码使用

```python
from quant import BacktestEngine
from quant.data import AkshareSource
from quant.strategy.examples import SMACrossStrategy
from datetime import date

# 创建回测引擎
engine = BacktestEngine(
    data_source=AkshareSource(),
    initial_cash=1_000_000,
    commission=0.0003
)

# 运行回测
result = engine.run(
    strategy=SMACrossStrategy,
    symbols=['000001', '600519'],
    start_date=date(2023, 1, 1),
    end_date=date(2024, 1, 1),
    fast_period=5,
    slow_period=20
)

# 查看结果
print(result.summary())
```

### 3. 自定义策略

```python
from quant.strategy import BaseStrategy
from quant.core.models import Bar

class MyStrategy(BaseStrategy):
    def __init__(self, period=20):
        super().__init__()
        self.period = period

    def on_bar(self, bar: Bar):
        # 获取历史数据
        history = self.history(bar.symbol, self.period)
        if len(history) < self.period:
            return

        # 计算均线
        closes = [b.close for b in history]
        ma = sum(closes) / len(closes)

        # 交易逻辑
        position = self.get_position(bar.symbol)

        if bar.close > ma and position.quantity == 0:
            shares = int(self.cash * 0.9 / bar.close / 100) * 100
            if shares > 0:
                self.buy(bar.symbol, shares)

        elif bar.close < ma and position.quantity > 0:
            self.sell(bar.symbol, position.quantity)
```

## 策略接口

### 生命周期钩子

| 方法 | 说明 |
|------|------|
| `on_init()` | 策略初始化时调用 |
| `on_start()` | 回测开始时调用 |
| `on_bar(bar)` | 每根K线触发 (必须实现) |
| `on_end()` | 回测结束时调用 |

### 交易接口

| 方法 | 说明 |
|------|------|
| `buy(symbol, quantity, limit_price)` | 买入 |
| `sell(symbol, quantity, limit_price)` | 卖出 |
| `close_position(symbol)` | 平仓 |

### 数据访问

| 属性/方法 | 说明 |
|-----------|------|
| `self.cash` | 当前现金 |
| `self.total_value` | 总资产 |
| `self.history(symbol, length)` | 历史K线 |
| `self.get_position(symbol)` | 当前持仓 |

## 内置策略

| 策略 | 说明 |
|------|------|
| SMACrossStrategy | 双均线交叉策略 |
| MomentumStrategy | 动量策略 |

## 项目结构

```
quant-platform/
├── quant/                 # 核心包
│   ├── core/             # 核心引擎
│   ├── data/             # 数据源
│   ├── strategy/         # 策略模块
│   └── analysis/         # 分析模块
├── web/                   # Web 界面
│   ├── app.py            # 主应用
│   └── pages/            # 子页面
├── examples/              # 使用示例
├── tests/                 # 测试文件
└── pyproject.toml         # 项目配置
```

## 版本历史

- v0.1.0 - 核心回测引擎 + 策略框架
- v0.2.0 - Web UI 界面

## License

MIT
