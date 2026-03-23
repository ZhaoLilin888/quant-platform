"""
Strategy code validation utilities
"""
import ast
import re
from typing import Tuple, List


# Forbidden imports and functions for security
FORBIDDEN_IMPORTS = [
    'os', 'sys', 'subprocess', 'socket', 'pickle', 'shutil',
    'tempfile', 'multiprocessing', 'threading', 'ctypes'
]

FORBIDDEN_BUILTINS = [
    'exec', 'eval', 'compile', 'open', '__import__',
    'globals', 'locals', 'vars', 'dir'
]

FORBIDDEN_PATTERNS = [
    r'__import__\s*\(',
    r'eval\s*\(',
    r'exec\s*\(',
    r'compile\s*\(',
    r'open\s*\([^)]*["\']w',
]


def validate_strategy_code(code: str) -> Tuple[bool, List[str]]:
    """
    Validate strategy code for syntax and security issues

    Args:
        code: Strategy code string

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []

    # 1. Check code length
    if len(code) > 10000:
        errors.append("代码长度超过限制 (最大10000字符)")

    # 2. Check for forbidden patterns using regex
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, code):
            errors.append(f"检测到禁止的操作: {pattern}")

    # 3. Parse AST and check for security issues
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        errors.append(f"语法错误: {e.msg} (行 {e.lineno})")
        return False, errors

    # Check imports
    for node in ast.walk(tree):
        # Check import statements
        if isinstance(node, ast.Import):
            for alias in node.names:
                module = alias.name.split('.')[0]
                if module in FORBIDDEN_IMPORTS:
                    errors.append(f"禁止导入模块: {module}")

        # Check from ... import statements
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                module = node.module.split('.')[0]
                if module in FORBIDDEN_IMPORTS:
                    errors.append(f"禁止导入模块: {module}")

        # Check function calls
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
                if func_name in FORBIDDEN_BUILTINS:
                    errors.append(f"禁止调用函数: {func_name}")

    # 4. Check for required class structure
    has_strategy_class = False
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            # Check if class inherits from BaseStrategy
            for base in node.bases:
                if isinstance(base, ast.Name) and base.id == 'BaseStrategy':
                    has_strategy_class = True

                    # Check for on_bar method
                    has_on_bar = False
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef) and item.name == 'on_bar':
                            has_on_bar = True
                            break

                    if not has_on_bar:
                        errors.append("策略类必须实现 on_bar 方法")
                    break

    if not has_strategy_class:
        errors.append("代码必须包含继承自 BaseStrategy 的策略类")

    is_valid = len(errors) == 0
    return is_valid, errors


def extract_strategy_class_name(code: str) -> str:
    """Extract the strategy class name from code"""
    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    if isinstance(base, ast.Name) and base.id == 'BaseStrategy':
                        return node.name
    except:
        pass
    return "CustomStrategy"


def get_code_suggestions() -> dict:
    """Get code snippets for quick insertion"""
    return {
        "买入信号": """# 买入信号
position = self.get_position(bar.symbol)
if position.quantity == 0:
    shares = int(self.cash * 0.9 / bar.close / 100) * 100
    if shares > 0:
        self.buy(bar.symbol, shares)
""",
        "卖出信号": """# 卖出信号
position = self.get_position(bar.symbol)
if position.quantity > 0:
    self.sell(bar.symbol, position.quantity)
""",
        "计算SMA": """# 计算简单移动平均
history = self.history(bar.symbol, period)
if len(history) >= period:
    closes = [b.close for b in history]
    sma = sum(closes[-period:]) / period
""",
        "计算EMA": """# 计算指数移动平均
def calc_ema(data, period):
    multiplier = 2 / (period + 1)
    ema = data[0]
    for price in data[1:]:
        ema = (price - ema) * multiplier + ema
    return ema
""",
        "获取持仓信息": """# 获取持仓信息
position = self.get_position(bar.symbol)
quantity = position.quantity      # 持仓数量
avg_cost = position.avg_cost      # 平均成本
market_value = position.market_value  # 市值
pnl = position.profit_loss        # 浮动盈亏
""",
        "止损止盈": """# 止损止盈
position = self.get_position(bar.symbol)
if position.quantity > 0:
    pnl_pct = (bar.close - position.avg_cost) / position.avg_cost
    if pnl_pct < -0.05:  # 止损 -5%
        self.sell(bar.symbol, position.quantity)
    elif pnl_pct > 0.10:  # 止盈 +10%
        self.sell(bar.symbol, position.quantity)
""",
    }
