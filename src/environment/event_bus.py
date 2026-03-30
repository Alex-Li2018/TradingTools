"""
Event Bus - 事件总线
管理实时数据流和事件订阅
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Callable, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import threading
import queue


class EventType(Enum):
    """事件类型"""
    # 市场事件
    MARKET_OPEN = "market_open"
    MARKET_CLOSE = "market_close"
    CALL_AUCTION = "call_auction"
    TRADING_SUSPEND = "trading_suspend"
    TRADING_RESUME = "trading_resume"

    # 价格事件
    PRICE_UPDATE = "price_update"
    PRICE_SPIKE = "price_spike"  # 价格异动
    PRICE_LIMIT = "price_limit"  # 涨跌停
    GAP_UP = "gap_up"  # 跳空高开
    GAP_DOWN = "gap_down"  # 跳空低开

    # 成交量事件
    VOLUME_SPIKE = "volume_spike"  # 成交量异动
    LARGE_ORDER = "large_order"  # 大单

    # 资金事件
    NORTHBOUND_INFLOW = "northbound_inflow"
    NORTHBOUND_OUTFLOW = "northbound_outflow"

    # 新闻事件
    BREAKING_NEWS = "breaking_news"
    ANNOUNCEMENT = "announcement"
    POLICY_CHANGE = "policy_change"

    # 情绪事件
    SENTIMENT_SHIFT = "sentiment_shift"
    SOCIAL_BUZZ = "social_buzz"


@dataclass
class Event:
    """事件基类"""
    event_type: EventType
    timestamp: datetime = field(default_factory=datetime.now)
    data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "data": self.data,
        }


@dataclass
class PriceEvent(Event):
    """价格事件"""
    symbol: str = ""
    price: float = 0.0
    change_percent: float = 0.0
    volume: int = 0


@dataclass
class NewsEvent(Event):
    """新闻事件"""
    title: str = ""
    content: str = ""
    source: str = ""
    sentiment: str = "neutral"
    related_symbols: List[str] = field(default_factory=list)


class Subscription:
    """订阅"""

    def __init__(self, event_types: List[EventType], callback: Callable, filters: Dict = None):
        self.event_types = event_types
        self.callback = callback
        self.filters = filters or {}
        self.active = True
        self.created_at = datetime.now()

    def should_notify(self, event: Event) -> bool:
        """判断是否应该通知"""
        if not self.active:
            return False

        if event.event_type not in self.event_types:
            return False

        # 应用过滤器
        for key, value in self.filters.items():
            if event.data.get(key) != value:
                return False

        return True


class EventBus:
    """事件总线"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self._subscriptions: List[Subscription] = []
        self._queue: queue.Queue = queue.Queue()
        self._running = False
        self._worker_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    def subscribe(
        self,
        event_types: List[EventType],
        callback: Callable,
        filters: Dict = None,
    ) -> Subscription:
        """
        订阅事件

        Args:
            event_types: 事件类型列表
            callback: 回调函数
            filters: 过滤器

        Returns:
            Subscription 对象
        """
        subscription = Subscription(event_types, callback, filters)
        with self._lock:
            self._subscriptions.append(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        """取消订阅"""
        subscription.active = False
        with self._lock:
            self._subscriptions.remove(subscription)

    def publish(self, event: Event) -> None:
        """
        发布事件

        Args:
            event: 事件对象
        """
        self._queue.put(event)

    def publish_async(self, event: Event) -> None:
        """异步发布事件"""
        threading.Thread(target=self.publish, args=(event,), daemon=True).start()

    def _process_event(self, event: Event) -> None:
        """处理事件"""
        with self._lock:
            subscriptions = list(self._subscriptions)

        for subscription in subscriptions:
            if subscription.should_notify(event):
                try:
                    subscription.callback(event)
                except Exception as e:
                    print(f"事件回调执行失败：{e}")

    def _worker(self) -> None:
        """工作线程"""
        while self._running:
            try:
                event = self._queue.get(timeout=0.1)
                self._process_event(event)
            except queue.Empty:
                continue
            except Exception as e:
                print(f"事件处理失败：{e}")

    def start(self) -> None:
        """启动事件总线"""
        if self._running:
            return

        self._running = True
        self._worker_thread = threading.Thread(target=self._worker, daemon=True)
        self._worker_thread.start()

    def stop(self) -> None:
        """停止事件总线"""
        self._running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=2.0)

    def get_subscription_count(self) -> int:
        """获取订阅数量"""
        return len(self._subscriptions)

    def clear(self) -> None:
        """清空所有订阅"""
        with self._lock:
            self._subscriptions.clear()


class AsyncEventBus:
    """异步事件总线（用于 FastAPI）"""

    def __init__(self):
        self._subscriptions: Dict[EventType, List[Callable]] = {}
        self._lock = asyncio.Lock()

    async def subscribe(self, event_type: EventType, callback: Callable) -> None:
        """订阅事件"""
        async with self._lock:
            if event_type not in self._subscriptions:
                self._subscriptions[event_type] = []
            self._subscriptions[event_type].append(callback)

    async def publish(self, event: Event) -> None:
        """发布事件"""
        callbacks = self._subscriptions.get(event.event_type, [])
        for callback in callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(event)
                else:
                    callback(event)
            except Exception as e:
                print(f"异步事件回调失败：{e}")

    async def clear(self) -> None:
        """清空所有订阅"""
        async with self._lock:
            self._subscriptions.clear()


# 事件检测器
class EventDetector:
    """事件检测器"""

    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus
        self._price_threshold = 0.03  # 3% 价格异动
        self._volume_threshold = 2.0  # 2 倍成交量异动

    def check_price_spike(self, symbol: str, current_price: float, prev_price: float) -> None:
        """检测价格异动"""
        change_percent = (current_price - prev_price) / prev_price

        if abs(change_percent) >= self._price_threshold:
            event = PriceEvent(
                event_type=EventType.PRICE_SPIKE,
                symbol=symbol,
                price=current_price,
                change_percent=change_percent,
            )
            self.event_bus.publish(event)

    def check_volume_spike(self, symbol: str, current_volume: int, avg_volume: int) -> None:
        """检测成交量异动"""
        if avg_volume == 0:
            return

        ratio = current_volume / avg_volume
        if ratio >= self._volume_threshold:
            event = Event(
                event_type=EventType.VOLUME_SPIKE,
                data={
                    "symbol": symbol,
                    "current_volume": current_volume,
                    "avg_volume": avg_volume,
                    "ratio": ratio,
                },
            )
            self.event_bus.publish(event)

    def check_price_limit(self, symbol: str, current_price: float, prev_close: float, limit_rate: float = 0.10) -> None:
        """检测涨跌停"""
        change_percent = (current_price - prev_close) / prev_close

        if change_percent >= limit_rate - 0.001:  # 考虑浮点误差
            event = PriceEvent(
                event_type=EventType.PRICE_LIMIT,
                symbol=symbol,
                price=current_price,
                change_percent=change_percent,
                data={"limit_type": "up"},
            )
            self.event_bus.publish(event)
        elif change_percent <= -limit_rate + 0.001:
            event = PriceEvent(
                event_type=EventType.PRICE_LIMIT,
                symbol=symbol,
                price=current_price,
                change_percent=change_percent,
                data={"limit_type": "down"},
            )
            self.event_bus.publish(event)
