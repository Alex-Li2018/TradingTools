"""
测试数据源适配器
"""

import pytest
from datetime import datetime, timedelta
from src.environment.adapters.tushare_adapter import TushareAdapter
from src.environment.adapters.sina_adapter import SinaAdapter


class TestTushareAdapter:
    """Tushare 适配器测试"""

    def test_validate_symbol(self):
        """测试股票代码验证"""
        adapter = TushareAdapter()

        assert adapter.validate_symbol("000001.SZ") is True
        assert adapter.validate_symbol("600036.SH") is True
        assert adapter.validate_symbol("invalid") is False
        assert adapter.validate_symbol("000001") is False

    def test_connect_without_token(self):
        """测试连接（无 token）"""
        adapter = TushareAdapter({"token": "invalid_token"})
        # Tushare 即使 token 无效也会创建对象，但在请求时会失败
        # 这里只验证连接流程不抛出异常
        result = adapter.connect()
        # 连接应该返回 True（对象创建成功），但 pro 可能无法正常请求
        assert adapter.name == "tushare"
        assert adapter._initialized == result


class TestSinaAdapter:
    """Sina 适配器测试"""

    def test_connect(self):
        """测试连接"""
        adapter = SinaAdapter()
        result = adapter.connect()

        assert result is True
        assert adapter.is_available() is True

    def test_convert_symbol(self):
        """测试股票代码转换"""
        adapter = SinaAdapter()

        assert adapter._convert_symbol("000001.SZ") == "sz000001"
        assert adapter._convert_symbol("600036.SH") == "sh600036"

    def test_get_realtime_quote(self):
        """测试获取实时行情（集成测试）"""
        adapter = SinaAdapter()
        adapter.connect()

        # 注意：这是一个集成测试，需要网络连接
        quote = adapter.get_realtime_quote("000001.SZ")

        # 如果网络正常，应该返回字典
        assert isinstance(quote, dict)
        # 如果数据获取成功，应该包含关键字段
        if quote:
            assert "symbol" in quote or "name" in quote


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
