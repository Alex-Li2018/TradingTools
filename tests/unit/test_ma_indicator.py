"""
测试 MA 指标
"""

import pytest
import pandas as pd
import numpy as np
from src.tools.technical.ma import MAIndicator


class TestMAIndicator:
    """MA 指标测试"""

    def test_ma_calculation(self):
        """测试 MA 计算"""
        # 创建测试数据
        data = pd.DataFrame({
            "close": [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
        })

        indicator = MAIndicator()
        result = indicator.execute(data, periods=[5])

        assert "ma5" in result.columns
        assert len(result) == len(data)
        # 第 0-3 个元素为 NaN（不足 5 个周期）
        assert pd.isna(result["ma5"].iloc[0])
        assert pd.isna(result["ma5"].iloc[3])
        # 第 4 个元素（索引 4）是前 5 个值的平均：(10+11+12+13+14)/5 = 12
        assert result["ma5"].iloc[4] == 12.0
        # 第 5 个元素（索引 5）是 (11+12+13+14+15)/5 = 13
        assert result["ma5"].iloc[5] == 13.0

    def test_get_signal_bullish(self):
        """测试多头信号"""
        # 创建明显的多头排列数据
        # 价格持续上涨，MA 应该呈现多头排列
        data = pd.DataFrame({
            "close": [10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30]
        })
        indicator = MAIndicator()
        result = indicator.execute(data)

        # 检查收盘价是否在 MA5 之上
        assert result["close"].iloc[-1] > result["ma5"].iloc[-1]

        # 获取信号（应该是多头或中性，取决于实现）
        signal = indicator.get_signal(result)
        # 由于价格持续上涨，至少不应该是空头
        assert signal in ["bullish", "neutral"]

    def test_empty_data(self):
        """测试空数据"""
        indicator = MAIndicator()
        result = indicator.execute(pd.DataFrame())

        assert result.empty


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
