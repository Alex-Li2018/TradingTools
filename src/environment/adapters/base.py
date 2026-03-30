"""
Base Adapter - 数据源适配器基类
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional, List, Dict, Any
import pandas as pd


class BaseAdapter(ABC):
    """数据源适配器基类"""

    def __init__(self, name: str, config: Optional[Dict] = None):
        self.name = name
        self.config = config or {}
        self._initialized = False

    @abstractmethod
    def connect(self) -> bool:
        """连接到数据源"""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """断开连接"""
        pass

    @abstractmethod
    def get_kline(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """
        获取 K 线数据

        Args:
            symbol: 股票代码
            timeframe: 时间周期 (1m/5m/15m/30m/60m/daily/weekly)
            start: 开始时间
            end: 结束时间

        Returns:
            DataFrame with columns: timestamp, open, high, low, close, volume, amount
        """
        pass

    @abstractmethod
    def get_financials(self, symbol: str, report_type: str) -> Dict[str, Any]:
        """
        获取财务数据

        Args:
            symbol: 股票代码
            report_type: 报表类型 (balance/income/cashflow)

        Returns:
            财务数据字典
        """
        pass

    @abstractmethod
    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """
        获取资金流向数据

        Args:
            symbol: 股票代码
            days: 天数

        Returns:
            资金流向数据
        """
        pass

    @abstractmethod
    def get_news(self, symbol: str, start: datetime, end: datetime) -> List[Dict]:
        """
        获取新闻数据

        Args:
            symbol: 股票代码
            start: 开始时间
            end: 结束时间

        Returns:
            新闻列表
        """
        pass

    def is_available(self) -> bool:
        """检查数据源是否可用"""
        return self._initialized

    def validate_symbol(self, symbol: str) -> bool:
        """验证股票代码格式"""
        # A 股格式：6 位数字 + .SH/.SZ
        import re
        pattern = r"^\d{6}\.(SH|SZ)$"
        return bool(re.match(pattern, symbol))
