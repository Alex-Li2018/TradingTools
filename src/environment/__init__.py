"""
Environment Layer - 环境层
提供统一的数据访问接口，屏蔽底层数据源差异
"""

from .adapters.base import BaseAdapter
from .adapters.tushare_adapter import TushareAdapter
from .adapters.baostock_adapter import BaostockAdapter
from .adapters.sina_adapter import SinaAdapter
from .market_rules import MarketRulesEngine, BoardType
from .event_bus import EventBus, AsyncEventBus, Event, EventType, EventDetector, PriceEvent, NewsEvent
from .data_manager import DataSourceManager
from .news_crawler import NewsCrawler, SinaNewsCrawler, CLSCrawler, EBCrawler, CompositeNewsCrawler

__all__ = [
    # Adapters
    "BaseAdapter",
    "TushareAdapter",
    "BaostockAdapter",
    "SinaAdapter",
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
    # News Crawler
    "NewsCrawler",
    "SinaNewsCrawler",
    "CLSCrawler",
    "EBCrawler",
    "CompositeNewsCrawler",
]
