"""
MA Indicator - 移动平均线指标
"""

import pandas as pd
import numpy as np

from ..base import BaseTool


class MAIndicator(BaseTool):
    """移动平均线指标"""

    def execute(self, data: pd.DataFrame, periods: list = None, **kwargs) -> pd.DataFrame:
        """
        计算移动平均线

        Args:
            data: 包含 close 列的 DataFrame
            periods: 周期列表，默认 [5, 10, 20, 60]

        Returns:
            包含 MA 列的 DataFrame
        """
        if data.empty or "close" not in data.columns:
            return pd.DataFrame()

        periods = periods or [5, 10, 20, 60]
        result = data.copy()

        for period in periods:
            result[f"ma{period}"] = data["close"].rolling(window=period).mean()

        return result

    def get_signal(self, data: pd.DataFrame) -> str:
        """
        获取 MA 信号

        Returns:
            'bullish' / 'bearish' / 'neutral'
        """
        if len(data) < 60:
            return "neutral"

        close = data["close"].iloc[-1]
        ma5 = data["ma5"].iloc[-1] if "ma5" in data.columns else data["close"].rolling(5).mean().iloc[-1]
        ma10 = data["ma10"].iloc[-1] if "ma10" in data.columns else data["close"].rolling(10).mean().iloc[-1]
        ma20 = data["ma20"].iloc[-1] if "ma20" in data.columns else data["close"].rolling(20).mean().iloc[-1]

        # 多头排列
        if close > ma5 > ma10 > ma20:
            return "bullish"
        # 空头排列
        elif close < ma5 < ma10 < ma20:
            return "bearish"
        else:
            return "neutral"
