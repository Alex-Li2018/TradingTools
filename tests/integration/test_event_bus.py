"""
Event Bus Tests - 事件总线测试
"""

import pytest
import time
from src.environment.event_bus import EventBus, EventType, Event, EventDetector


class TestEventBus:
    """事件总线测试"""

    def test_subscribe_and_publish(self):
        """测试订阅和发布"""
        bus = EventBus()
        received_events = []

        def callback(event):
            received_events.append(event)

        # 订阅
        subscription = bus.subscribe([EventType.PRICE_SPIKE], callback)
        assert bus.get_subscription_count() == 1

        # 发布
        event = Event(event_type=EventType.PRICE_SPIKE, data={"symbol": "000001.SZ"})
        bus.start()
        bus.publish(event)

        # 等待处理
        time.sleep(0.5)

        bus.stop()
        assert len(received_events) == 1
        assert received_events[0].data["symbol"] == "000001.SZ"

    def test_unsubscribe(self):
        """测试取消订阅"""
        bus = EventBus()
        received_events = []

        def callback(event):
            received_events.append(event)

        subscription = bus.subscribe([EventType.PRICE_SPIKE], callback)
        bus.unsubscribe(subscription)

        assert bus.get_subscription_count() == 0

    def test_event_filters(self):
        """测试事件过滤器"""
        bus = EventBus()
        received_events = []

        def callback(event):
            received_events.append(event)

        # 带过滤器的订阅（只接收 000001.SZ 的事件）
        bus.subscribe(
            [EventType.PRICE_SPIKE],
            callback,
            filters={"symbol": "000001.SZ"},
        )

        # 发布匹配过滤器的事件
        event1 = Event(event_type=EventType.PRICE_SPIKE, data={"symbol": "000001.SZ"})
        # 发布不匹配过滤器的事件
        event2 = Event(event_type=EventType.PRICE_SPIKE, data={"symbol": "600036.SH"})

        bus.start()
        bus.publish(event1)
        bus.publish(event2)
        time.sleep(0.5)
        bus.stop()

        # 只应该收到 1 个事件
        assert len(received_events) == 1
        assert received_events[0].data["symbol"] == "000001.SZ"


class TestEventDetector:
    """事件检测器测试"""

    def test_price_spike_detection(self):
        """测试价格异动检测"""
        bus = EventBus()
        detector = EventDetector(bus)

        detected = []
        bus.subscribe([EventType.PRICE_SPIKE], lambda e: detected.append(e))

        # 价格涨幅超过 3%
        detector.check_price_spike("000001.SZ", 10.3, 10.0)

        bus.start()
        time.sleep(0.5)
        bus.stop()

        assert len(detected) == 1

    def test_price_spike_no_trigger(self):
        """测试价格异动不触发"""
        bus = EventBus()
        detector = EventDetector(bus)

        detected = []
        bus.subscribe([EventType.PRICE_SPIKE], lambda e: detected.append(e))

        # 价格涨幅小于 3%
        detector.check_price_spike("000001.SZ", 10.2, 10.0)  # 2% 涨幅

        bus.start()
        time.sleep(0.5)
        bus.stop()

        assert len(detected) == 0

    def test_volume_spike_detection(self):
        """测试成交量异动检测"""
        bus = EventBus()
        detector = EventDetector(bus)

        detected = []
        bus.subscribe([EventType.VOLUME_SPIKE], lambda e: detected.append(e))

        # 成交量是平均的 3 倍
        detector.check_volume_spike("000001.SZ", 30000, 10000)

        bus.start()
        time.sleep(0.5)
        bus.stop()

        assert len(detected) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
