"""
Data Source Manager Tests - 数据源管理器测试
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta
from src.environment.data_manager import DataSourceManager
from src.environment.adapters.tushare_adapter import TushareAdapter
from src.environment.adapters.sina_adapter import SinaAdapter


class TestDataSourceManager:
    """数据源管理器测试"""

    def test_initialization(self):
        """测试初始化"""
        config = {
            "data_sources": {
                "tushare": {"token": "test_token", "qps_limit": 5},
                "sina": {"enabled": True},
            }
        }
        manager = DataSourceManager(config)

        # 手动注册模拟适配器（不使用真实 API）
        class MockAdapter:
            def __init__(self, name):
                self.name = name
                self._initialized = True

            def is_available(self):
                return self._initialized

        manager.register_adapter("mock", MockAdapter("mock"))
        manager._initialized = True

        assert manager.get_available_sources() == ["mock"]

    def test_cache_key_generation(self):
        """测试缓存键生成"""
        manager = DataSourceManager()

        key1 = manager._get_cache_key("kline", symbol="000001.SZ", timeframe="daily")
        key2 = manager._get_cache_key("kline", symbol="000001.SZ", timeframe="daily")
        key3 = manager._get_cache_key("kline", symbol="600036.SH", timeframe="daily")

        assert key1 == key2
        assert key1 != key3

    def test_cache_validity(self):
        """测试缓存有效性"""
        manager = DataSourceManager()

        key = "test_key"
        manager._cache[key] = "test_value"
        manager._cache_timestamp[key] = datetime.now()

        # 缓存应该有效（默认 60 秒）
        assert manager._is_cache_valid(key, ttl_seconds=60) is True

        # 设置很短的 TTL，缓存应该失效
        assert manager._is_cache_valid(key, ttl_seconds=0) is False

    def test_clear_cache(self):
        """测试清除缓存"""
        manager = DataSourceManager()

        manager._cache["key1"] = "value1"
        manager._cache["key2"] = "value2"
        manager._cache_timestamp["key1"] = datetime.now()
        manager._cache_timestamp["key2"] = datetime.now()

        # 清除所有缓存
        manager.clear_cache()
        assert len(manager._cache) == 0

        # 重新添加
        manager._cache["pattern_test"] = "value"
        manager._cache_timestamp["pattern_test"] = datetime.now()

        # 按模式清除
        manager.clear_cache("pattern_")
        assert len(manager._cache) == 0


class TestSinaAdapter:
    """Sina 适配器测试"""

    def test_realtime_quote(self):
        """测试实时行情获取"""
        adapter = SinaAdapter()

        if not adapter.connect():
            pytest.skip("无法连接到 Sina")

        quote = adapter.get_realtime_quote("000001.SZ")

        # 如果连接成功，应该返回数据
        if quote:
            assert "symbol" in quote or "name" in quote
            assert "open" in quote or "close" in quote

    def test_level2_quote(self):
        """测试 Level2 行情"""
        adapter = SinaAdapter()

        if not adapter.connect():
            pytest.skip("无法连接到 Sina")

        level2 = adapter.get_level2_quote("000001.SZ")

        if level2:
            assert "bid1" in level2
            assert "ask1" in level2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
