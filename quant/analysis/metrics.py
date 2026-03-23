"""
Performance metrics calculation.
"""
from typing import Dict, Any
import pandas as pd
import numpy as np


def calculate_returns(portfolio_df: pd.DataFrame) -> pd.Series:
    """Calculate daily returns from portfolio values"""
    if portfolio_df.empty:
        return pd.Series()
    return portfolio_df['total_value'].pct_change().dropna()


def calculate_cumulative_returns(returns: pd.Series) -> pd.Series:
    """Calculate cumulative returns"""
    if returns.empty:
        return pd.Series()
    return (1 + returns).cumprod() - 1


def calculate_annual_return(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Calculate annualized return"""
    if returns.empty:
        return 0.0
    cumulative = (1 + returns).prod()
    n_periods = len(returns)
    return cumulative ** (periods_per_year / n_periods) - 1 if n_periods > 0 else 0.0


def calculate_sharpe_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.03,
    periods_per_year: int = 252
) -> float:
    """
    Calculate Sharpe ratio.

    Args:
        returns: Daily returns series
        risk_free_rate: Annual risk-free rate (default: 3%)
        periods_per_year: Number of periods per year

    Returns:
        Sharpe ratio
    """
    if returns.empty or returns.std() == 0:
        return 0.0

    excess_returns = returns - risk_free_rate / periods_per_year
    return np.sqrt(periods_per_year) * excess_returns.mean() / returns.std()


def calculate_max_drawdown(portfolio_df: pd.DataFrame) -> Dict[str, float]:
    """
    Calculate maximum drawdown.

    Returns:
        Dict with 'max_drawdown', 'peak_date', 'trough_date'
    """
    if portfolio_df.empty:
        return {'max_drawdown': 0.0, 'peak_date': None, 'trough_date': None}

    values = portfolio_df['total_value']
    cummax = values.cummax()
    drawdown = (values - cummax) / cummax

    max_dd = abs(drawdown.min())

    # Find peak and trough dates
    trough_idx = drawdown.idxmin()
    peak_idx = cummax[:trough_idx].idxmax() if len(cummax[:trough_idx]) > 0 else None

    return {
        'max_drawdown': max_dd,
        'peak_date': peak_idx,
        'trough_date': trough_idx,
    }


def calculate_sortino_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.03,
    periods_per_year: int = 252
) -> float:
    """
    Calculate Sortino ratio (uses downside deviation instead of standard deviation).

    Args:
        returns: Daily returns series
        risk_free_rate: Annual risk-free rate
        periods_per_year: Number of periods per year

    Returns:
        Sortino ratio
    """
    if returns.empty:
        return 0.0

    excess_returns = returns - risk_free_rate / periods_per_year
    downside_returns = returns[returns < 0]
    downside_std = downside_returns.std()

    if downside_std == 0:
        return 0.0

    return np.sqrt(periods_per_year) * excess_returns.mean() / downside_std


def calculate_calmar_ratio(
    returns: pd.Series,
    portfolio_df: pd.DataFrame,
    periods_per_year: int = 252
) -> float:
    """Calculate Calmar ratio (annual return / max drawdown)"""
    annual_return = calculate_annual_return(returns, periods_per_year)
    max_dd_info = calculate_max_drawdown(portfolio_df)

    if max_dd_info['max_drawdown'] == 0:
        return 0.0

    return annual_return / max_dd_info['max_drawdown']


def calculate_trade_statistics(trades: list) -> Dict[str, Any]:
    """Calculate trade-related statistics"""
    if not trades:
        return {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'win_rate': 0.0,
            'avg_profit': 0.0,
            'avg_loss': 0.0,
            'profit_factor': 0.0,
        }

    # Note: This is simplified - proper implementation would match buy/sell pairs
    total = len(trades)
    winning = sum(1 for t in trades if hasattr(t, 'pnl') and t.pnl > 0)
    losing = total - winning

    return {
        'total_trades': total,
        'winning_trades': winning,
        'losing_trades': losing,
        'win_rate': winning / total if total > 0 else 0.0,
        'avg_profit': 0.0,  # Would need proper trade pairing
        'avg_loss': 0.0,
        'profit_factor': 0.0,
    }


def calculate_volatility(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Calculate annualized volatility"""
    if returns.empty:
        return 0.0
    return returns.std() * np.sqrt(periods_per_year)


def calculate_all_metrics(
    portfolio_df: pd.DataFrame,
    returns: pd.Series,
    trades: list = None
) -> Dict[str, Any]:
    """Calculate all performance metrics"""
    metrics = {
        'total_return': 0.0,
        'annual_return': 0.0,
        'sharpe_ratio': 0.0,
        'sortino_ratio': 0.0,
        'calmar_ratio': 0.0,
        'max_drawdown': 0.0,
        'volatility': 0.0,
    }

    if portfolio_df.empty:
        return metrics

    values = portfolio_df['total_value']
    initial_value = values.iloc[0]
    final_value = values.iloc[-1]

    metrics['total_return'] = (final_value / initial_value) - 1
    metrics['annual_return'] = calculate_annual_return(returns)
    metrics['sharpe_ratio'] = calculate_sharpe_ratio(returns)
    metrics['sortino_ratio'] = calculate_sortino_ratio(returns)
    metrics['calmar_ratio'] = calculate_calmar_ratio(returns, portfolio_df)

    max_dd_info = calculate_max_drawdown(portfolio_df)
    metrics['max_drawdown'] = max_dd_info['max_drawdown']

    metrics['volatility'] = calculate_volatility(returns)

    if trades:
        trade_stats = calculate_trade_statistics(trades)
        metrics.update(trade_stats)

    return metrics
