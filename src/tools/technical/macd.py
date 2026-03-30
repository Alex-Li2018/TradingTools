"""
MACD Indicator - 异同移动平均指标
"""

import pandas as pd
import numpy as np

from ..base import BaseTool


class MACDIndicator(BaseTool):
    """MACD 指标"""

    def __init__(self, config: dict = None):
        super().__init__(config)
        self.fast_period = config.get("fast_period", 12) if config else 12
        self.slow_period = config.get("slow_period", 26) if config else 26
        self.signal_period = config.get("signal_period", 9) if config else 9

    def execute(self, data: pd.DataFrame, **kwargs) -> pd.DataFrame:
        """
        计算 MACD

        Args:
            data: 包含 close 列的 DataFrame

        Returns:
            包含 dif/dea/histogram 列的 DataFrame
        """
        if data.empty or "close" not in data.columns:
            return pd.DataFrame()

        result = data.copy()
        close = data["close"]

        # 计算 EMA
        ema_fast = close.ewm(span=self.fast_period, adjust=False).mean()
        ema_slow = close.ewm(span=self.slow_period, adjust=False).mean()

        # 计算 DIF
        result["dif"] = ema_fast - ema_slow

        # 计算 DEA (Signal)
        result["dea"] = result["dif"].ewm(span=self.signal_period, adjust=False).mean()

        # 计算 MACD 柱状图
        result["histogram"] = result["dif"] - result["dea"]

        return result

    def get_signal(self, data: pd.DataFrame) -> str:
        """
        获取 MACD 信号

        Returns:
            'bullish' / 'bearish' / 'neutral'
        """
        if len(data) < 30 or "dif" not in data.columns:
            return "neutral"

        dif = data["dif"].iloc[-1]
        dea = data["dea"].iloc[-1]
        hist = data["histogram"].iloc[-1]

        # 金叉
        if dif > dea and hist > 0:
            return "bullish"
        # 死叉
        elif dif < dea and hist < 0:
            return "bearish"
        else:
            return "neutral"
