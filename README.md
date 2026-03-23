# Quant Platform

一个轻量级的量化交易回测平台，支持在线数据源和灵活的策略定义。

## 特性

- 🚀 简洁的策略接口，易于扩展
- 📊 支持多种在线数据源 (Tushare, Akshare)
- 📈 完整的绩效分析报告
- 🔧 灵活的回测参数配置

## 快速开始

### 安装

```bash
pip install -e .
```

### 定义策略

```python
from quant.strategy import BaseStrategy

class MyStrategy(BaseStrategy):
    def on_bar(self, bar):
        # 你的策略逻辑
        pass
```

### 运行回测

```python
from quant import BacktestEngine
from quant.data import TushareSource
from datetime import date

engine = BacktestEngine(
    data_source=TushareSource(token="your_token"),
    initial_cash=1_000_000
)

result = engine.run(
    strategy=MyStrategy,
    symbols=["000001.SZ"],
    start_date=date(2023, 1, 1),
    end_date=date(2024, 1, 1)
)

print(f"总收益率: {result.metrics.total_return:.2%}")
```

## 文档

- [策略开发指南](docs/strategy.md)
- [API参考](docs/api.md)

## License

MIT
