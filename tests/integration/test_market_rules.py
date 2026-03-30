"""
Environment Layer Tests - 环境层测试
"""

import pytest
from datetime import datetime, timedelta
from src.environment.market_rules import MarketRulesEngine, BoardType


class TestMarketRulesEngine:
    """市场规则引擎测试"""

    def test_get_board_type_main(self):
        """测试主板识别"""
        engine = MarketRulesEngine()

        assert engine.get_board_type("600036.SH") == BoardType.MAIN
        assert engine.get_board_type("000001.SZ") == BoardType.MAIN

    def test_get_board_type_star(self):
        """测试科创板识别"""
        engine = MarketRulesEngine()

        assert engine.get_board_type("688001.SH") == BoardType.STAR
        assert engine.get_board_type("688999.SH") == BoardType.STAR

    def test_get_board_type_chinext(self):
        """测试创业板识别"""
        engine = MarketRulesEngine()

        assert engine.get_board_type("300001.SZ") == BoardType.CHINEXT
        assert engine.get_board_type("301000.SZ") == BoardType.CHINEXT

    def test_get_price_limit(self):
        """测试涨跌停限制"""
        engine = MarketRulesEngine()

        assert engine.get_price_limit("600036.SH") == 0.10  # 主板 10%
        assert engine.get_price_limit("688001.SH") == 0.20  # 科创板 20%
        assert engine.get_price_limit("300001.SZ") == 0.20  # 创业板 20%

    def test_is_trading_time_weekend(self):
        """测试周末非交易时间"""
        engine = MarketRulesEngine()

        # 找一个周末的日期
        saturday = datetime(2026, 3, 28, 10, 0)  # 周六
        assert engine.is_trading_time(saturday) is False

    def test_is_trading_time_weekday(self):
        """测试工作日交易时间"""
        engine = MarketRulesEngine()

        # 找一个工作日的交易时间
        monday = datetime(2026, 3, 30, 10, 0)  # 周一上午 10 点
        assert engine.is_trading_time(monday) is True

    def test_is_trading_time_night(self):
        """测试夜间非交易时间"""
        engine = MarketRulesEngine()

        night = datetime(2026, 3, 30, 20, 0)  # 晚上 8 点
        assert engine.is_trading_time(night) is False

    def test_get_market_status(self):
        """测试获取市场状态"""
        engine = MarketRulesEngine()

        status = engine.get_market_status()

        assert "status" in status
        assert "is_trading" in status
        assert "next_open" in status
        assert status["status"] in ["trading", "closed", "call_auction"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
