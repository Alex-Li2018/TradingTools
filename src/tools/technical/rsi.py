"""
RSI Indicator - 相对强弱指标
"""

import pandas as pd
import numpy as np

from ..base import BaseTool


class RSIIndicator(BaseTool):
    """RSI 指标"""

    def __init__(self, config: dict = None):
        super().__init__(config)
        self.period = config.get("period", 14) if config else 14

    def execute(self, data: pd.DataFrame, **kwargs) -> pd.DataFrame:
        """
        计算 RSI

        Args:
            data: 包含 close 列的 DataFrame

        Returns:
            包含 rsi 列的 DataFrame
        """
        if data.empty or "close" not in data.columns:
            return pd.DataFrame()

        result = data.copy()
        close = data["close"]

        # 计算价格变化
        delta = close.diff()

        # 分离涨跌
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)

        # 计算平均涨跌
        avg_gain = gain.rolling(window=self.period).mean()
        avg_loss = loss.rolling(window=self.period).mean()

        # 计算 RS 和 RSI
        rs = avg_gain / avg_loss
        result["rsi"] = 100 - (100 / (1 + rs))

        return result

    def get_signal(self, data: pd.DataFrame) -> str:
        """
        获取 RSI 信号

        Returns:
            'overbought' / 'oversold' / 'neutral'
        """
        if len(data) < self.period + 1 or "rsi" not in data.columns:
            return "neutral"

        rsi = data["rsi"].iloc[-1]

        if rsi >= 70:
            return "overbought"
        elif rsi <= 30:
            return "oversold"
        else:
            return "neutral"
