"""
Environment Layer - 环境层
提供统一的数据访问接口，屏蔽底层数据源差异
"""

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
from .market_rules import MarketRulesEngine, BoardType
from .event_bus import EventBus, AsyncEventBus, Event, EventType, EventDetector, PriceEvent, NewsEvent
from .data_manager import DataSourceManager

__all__ = [
    # Adapters
    "BaseAdapter",
    "TushareAdapter",
    "BaostockAdapter",
    "SinaAdapter",
    "QQAdapter",
    "CLSAdapter",
    "EastMoneyAdapter",
    "CnInfoAdapter",
    "XueQiuAdapter",
    "Century21Adapter",
    # Market Rules
    "MarketRulesEngine",
    "BoardType",
    # Event Bus
    "EventBus",
    "AsyncEventBus",
    "Event",
    "EventType",
    "EventDetector",
    "PriceEvent",
    "NewsEvent",
    # Data Manager
    "DataSourceManager",
]
