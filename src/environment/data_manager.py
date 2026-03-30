"""
Data Source Manager - 数据源管理器
统一管理多个数据源，支持故障转移和缓存
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import pandas as pd
import threading
from .adapters.base import BaseAdapter
from .adapters.tushare_adapter import TushareAdapter
from .adapters.baostock_adapter import BaostockAdapter
from .adapters.sina_adapter import SinaAdapter
from .adapters.qq_adapter import QQAdapter
from .adapters.cls_adapter import CLSAdapter
from .adapters.eastmoney_adapter import EastMoneyAdapter
from .adapters.cninfo_adapter import CnInfoAdapter
from .adapters.xueqiu_adapter import XueQiuAdapter
from .adapters.century21_adapter import Century21Adapter


class DataSourceManager:
    """数据源管理器"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self._adapters: Dict[str, BaseAdapter] = {}
        self._cache: Dict[str, Any] = {}
        self._cache_timestamp: Dict[str, datetime] = {}
        self._lock = threading.Lock()
        self._initialized = False

    def register_adapter(self, name: str, adapter: BaseAdapter) -> None:
        """注册数据源适配器"""
        self._adapters[name] = adapter

    def initialize(self) -> bool:
        """初始化所有数据源"""
        if self._initialized:
            return True

        # 从配置创建适配器
        ds_config = self.config.get("data_sources", {})

        # Tushare
        if "tushare" in self._adapters or ds_config.get("tushare"):
            tushare_config = ds_config.get("tushare", {})
            adapter = TushareAdapter(tushare_config)
            if adapter.connect():
                self.register_adapter("tushare", adapter)

        # Baostock
        if "baostock" in self._adapters or ds_config.get("baostock"):
            baostock_config = ds_config.get("baostock", {})
            adapter = BaostockAdapter(baostock_config)
            if adapter.connect():
                self.register_adapter("baostock", adapter)

        # Sina
        if "sina" in self._adapters or ds_config.get("sina"):
            adapter = SinaAdapter()
            if adapter.connect():
                self.register_adapter("sina", adapter)

        # QQ (腾讯财经)
        if "qq" in self._adapters or ds_config.get("qq"):
            adapter = QQAdapter()
            if adapter.connect():
                self.register_adapter("qq", adapter)

        # CLS (财联社)
        if "cls" in self._adapters or ds_config.get("cls"):
            adapter = CLSAdapter()
            if adapter.connect():
                self.register_adapter("cls", adapter)

        # EastMoney (东方财富)
        if "eastmoney" in self._adapters or ds_config.get("eastmoney"):
            adapter = EastMoneyAdapter()
            if adapter.connect():
                self.register_adapter("eastmoney", adapter)

        # CnInfo (巨潮资讯)
        if "cninfo" in self._adapters or ds_config.get("cninfo"):
            adapter = CnInfoAdapter()
            if adapter.connect():
                self.register_adapter("cninfo", adapter)

        # XueQiu (雪球)
        if "xueqiu" in self._adapters or ds_config.get("xueqiu"):
            xueqiu_config = ds_config.get("xueqiu", {})
            adapter = XueQiuAdapter(xueqiu_config)
            if adapter.connect():
                self.register_adapter("xueqiu", adapter)

        # Century21 (21 世纪经济报道)
        if "21century" in self._adapters or ds_config.get("21century"):
            adapter = Century21Adapter()
            if adapter.connect():
                self.register_adapter("21century", adapter)

        self._initialized = len(self._adapters) > 0
        return self._initialized

    def _get_cache_key(self, prefix: str, **kwargs) -> str:
        """生成缓存键"""
        key_parts = [prefix] + [f"{k}={v}" for k, v in sorted(kwargs.items())]
        return "|".join(key_parts)

    def _is_cache_valid(self, key: str, ttl_seconds: int = 60) -> bool:
        """检查缓存是否有效"""
        if key not in self._cache_timestamp:
            return False

        age = (datetime.now() - self._cache_timestamp[key]).total_seconds()
        return age < ttl_seconds

    def get_kline(
        self,
        symbol: str,
        timeframe: str = "daily",
        start: datetime = None,
        end: datetime = None,
        use_cache: bool = True,
    ) -> pd.DataFrame:
        """
        获取 K 线数据（支持故障转移）

        Args:
            symbol: 股票代码
            timeframe: 时间周期
            start: 开始时间
            end: 结束时间
            use_cache: 是否使用缓存

        Returns:
            K 线数据 DataFrame
        """
        # 检查缓存
        cache_key = self._get_cache_key("kline", symbol=symbol, timeframe=timeframe)
        if use_cache and self._is_cache_valid(cache_key, ttl_seconds=300):
            return self._cache.get(cache_key, pd.DataFrame())

        # 尝试所有适配器
        primary = self.config.get("data_sources", {}).get("primary", "tushare")
        fallback = self.config.get("data_sources", {}).get("fallback", "baostock")

        adapters_to_try = [primary, fallback] + [k for k in self._adapters.keys() if k not in [primary, fallback]]

        for adapter_name in adapters_to_try:
            adapter = self._adapters.get(adapter_name)
            if not adapter or not adapter.is_available():
                continue

            try:
                df = adapter.get_kline(symbol, timeframe, start, end)
                if not df.empty:
                    # 缓存结果
                    with self._lock:
                        self._cache[cache_key] = df
                        self._cache_timestamp[cache_key] = datetime.now()
                    return df
            except Exception as e:
                print(f"数据源 {adapter_name} 获取 K 线失败：{e}")
                continue

        return pd.DataFrame()

    def get_realtime_quote(self, symbol: str, use_cache: bool = False) -> Dict[str, Any]:
        """获取实时行情"""
        # 实时行情通常不使用缓存
        cache_key = self._get_cache_key("quote", symbol=symbol)

        if use_cache and self._is_cache_valid(cache_key, ttl_seconds=10):
            return self._cache.get(cache_key, {})

        # 优先使用 Sina 获取实时行情
        sina_adapter = self._adapters.get("sina")
        if sina_adapter and sina_adapter.is_available():
            quote = sina_adapter.get_realtime_quote(symbol)
            if quote:
                with self._lock:
                    self._cache[cache_key] = quote
                    self._cache_timestamp[cache_key] = datetime.now()
                return quote

        # 备选 Tushare
        tushare_adapter = self._adapters.get("tushare")
        if tushare_adapter and tushare_adapter.is_available():
            return tushare_adapter.get_realtime_quote(symbol)

        return {}

    def get_financials(self, symbol: str, report_type: str = "all") -> Dict[str, Any]:
        """获取财务数据"""
        cache_key = self._get_cache_key("financials", symbol=symbol, report_type=report_type)

        # 财务数据缓存时间长（1 天）
        if self._is_cache_valid(cache_key, ttl_seconds=86400):
            return self._cache.get(cache_key, {})

        # 优先使用 Tushare
        tushare_adapter = self._adapters.get("tushare")
        if tushare_adapter and tushare_adapter.is_available():
            data = tushare_adapter.get_financials(symbol, report_type)
            if data:
                with self._lock:
                    self._cache[cache_key] = data
                    self._cache_timestamp[cache_key] = datetime.now()
                return data

        return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """获取资金流向"""
        cache_key = self._get_cache_key("capital_flow", symbol=symbol, days=days)

        if self._is_cache_valid(cache_key, ttl_seconds=3600):
            return self._cache.get(cache_key, {})

        tushare_adapter = self._adapters.get("tushare")
        if tushare_adapter and tushare_adapter.is_available():
            data = tushare_adapter.get_capital_flow(symbol, days)
            if data:
                with self._lock:
                    self._cache[cache_key] = data
                    self._cache_timestamp[cache_key] = datetime.now()
                return data

        return {}

    def get_northbound_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """获取北向资金流向"""
        cache_key = self._get_cache_key("northbound", symbol=symbol, days=days)

        if self._is_cache_valid(cache_key, ttl_seconds=3600):
            return self._cache.get(cache_key, {})

        tushare_adapter = self._adapters.get("tushare")
        if tushare_adapter and tushare_adapter.is_available():
            data = tushare_adapter.get_northbound_flow(symbol, days)
            if data:
                with self._lock:
                    self._cache[cache_key] = data
                    self._cache_timestamp[cache_key] = datetime.now()
                return data

        return {}

    def clear_cache(self, key_pattern: str = None) -> None:
        """
        清除缓存

        Args:
            key_pattern: 可选，只清除匹配的模式
        """
        with self._lock:
            if key_pattern:
                keys_to_remove = [k for k in self._cache.keys() if key_pattern in k]
                for key in keys_to_remove:
                    del self._cache[key]
                    del self._cache_timestamp[key]
            else:
                self._cache.clear()
                self._cache_timestamp.clear()

    def get_available_sources(self) -> List[str]:
        """获取可用的数据源列表"""
        return [name for name, adapter in self._adapters.items() if adapter.is_available()]

    def shutdown(self) -> None:
        """关闭所有数据源"""
        for adapter in self._adapters.values():
            try:
                adapter.disconnect()
            except Exception:
                pass
        self.clear_cache()
        self._initialized = False
