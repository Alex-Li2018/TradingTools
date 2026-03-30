"""
Environment Layer Example - 环境层使用示例
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
from src.environment import (
    DataSourceManager,
    MarketRulesEngine,
    EventBus,
    EventType,
    EventDetector,
    SinaAdapter,
    CompositeNewsCrawler,
    SinaNewsCrawler,
    CLSCrawler,
)


def example_data_source_manager():
    """数据源管理器示例"""
    print("=" * 50)
    print("数据源管理器示例")
    print("=" * 50)

    config = {
        "data_sources": {
            "tushare": {"token": "your_token_here", "qps_limit": 5},
            "sina": {"enabled": True},
        }
    }

    manager = DataSourceManager(config)

    # 初始化
    if not manager.initialize():
        print("初始化失败，使用模拟数据演示")

        # 使用 Sina（不需要 token）
        sina = SinaAdapter()
        sina.connect()
        manager.register_adapter("sina", sina)

    # 获取实时行情
    quote = manager.get_realtime_quote("000001.SZ")
    if quote:
        print(f"\n平安银行 实时行情:")
        print(f"  当前价：{quote.get('close', 'N/A')}")
        print(f"  开盘：{quote.get('open', 'N/A')}")
        print(f"  最高：{quote.get('high', 'N/A')}")
        print(f"  最低：{quote.get('low', 'N/A')}")
        print(f"  成交量：{quote.get('volume', 'N/A')}")
    else:
        print("无法获取实时行情")

    # 获取 K 线数据
    end = datetime.now()
    start = end - timedelta(days=30)

    kline = manager.get_kline("000001.SZ", "daily", start, end)
    if not kline.empty:
        print(f"\n近 30 日 K 线数据:")
        print(kline[["timestamp", "close", "volume"]].tail())
    else:
        print("无法获取 K 线数据")

    # 可用数据源
    print(f"\n可用数据源：{manager.get_available_sources()}")

    manager.shutdown()


def example_market_rules():
    """市场规则引擎示例"""
    print("\n" + "=" * 50)
    print("市场规则引擎示例")
    print("=" * 50)

    engine = MarketRulesEngine()

    # 判断板块
    stocks = ["000001.SZ", "600036.SH", "688001.SH", "300001.SZ"]
    for stock in stocks:
        board = engine.get_board_type(stock)
        limit = engine.get_price_limit(stock)
        print(f"{stock}: 板块={board.value}, 涨跌停={limit * 100}%")

    # 市场状态
    status = engine.get_market_status()
    print(f"\n当前市场状态：{status['status']}")
    print(f"  是否交易中：{status['is_trading']}")
    print(f"  下次开盘：{status['next_open']}")
    print(f"  下次收盘：{status['next_close']}")


def example_event_bus():
    """事件总线示例"""
    print("\n" + "=" * 50)
    print("事件总线示例")
    print("=" * 50)

    bus = EventBus()
    detector = EventDetector(bus)

    # 订阅价格异动事件
    def on_price_spike(event):
        print(f"\n价格异动检测：{event.data.get('symbol')} 涨幅 {event.data.get('change_percent', 0) * 100:.2f}%")

    def on_volume_spike(event):
        print(f"\n成交量异动检测：{event.data.get('symbol')} 量比 {event.data.get('ratio', 0):.2f}")

    bus.subscribe([EventType.PRICE_SPIKE], on_price_spike)
    bus.subscribe([EventType.VOLUME_SPIKE], on_volume_spike)

    # 启动事件总线
    bus.start()

    # 模拟检测
    print("模拟价格异动检测...")
    detector.check_price_spike("000001.SZ", 10.5, 10.0)  # 5% 涨幅
    detector.check_volume_spike("000001.SZ", 50000, 10000)  # 5 倍量

    # 等待处理
    import time

    time.sleep(0.5)
    bus.stop()


def example_news_crawler():
    """新闻爬虫示例"""
    print("\n" + "=" * 50)
    print("新闻爬虫示例")
    print("=" * 50)

    # 组合爬虫
    crawler = CompositeNewsCrawler()
    crawler.add_crawler(SinaNewsCrawler({"crawl_delay": 1.0}))
    crawler.add_crawler(CLSCrawler({"crawl_delay": 2.0}))

    # 获取新闻
    print("获取最新财经新闻...")
    news_list = crawler.get_all_news(limit_per_source=5)

    print(f"\n获取到 {len(news_list)} 条新闻:")
    for i, news in enumerate(news_list[:10], 1):
        print(f"{i}. [{news['source']}] {news['title'][:50]}...")

    # 情感摘要
    summary = crawler.get_sentiment_summary(news_list)
    print(f"\n情感摘要:")
    print(f"  总体：{summary['overall']}")
    print(f"  正面：{summary['positive']}")
    print(f"  中性：{summary['neutral']}")
    print(f"  负面：{summary['negative']}")


def main():
    """运行所有示例"""
    print("\n" + "=" * 60)
    print("TradingAgent Environment Layer Examples")
    print("=" * 60)

    # 数据源管理器
    try:
        example_data_source_manager()
    except Exception as e:
        print(f"数据源管理器示例失败：{e}")

    # 市场规则引擎
    try:
        example_market_rules()
    except Exception as e:
        print(f"市场规则引擎示例失败：{e}")

    # 事件总线
    try:
        example_event_bus()
    except Exception as e:
        print(f"事件总线示例失败：{e}")

    # 新闻爬虫
    try:
        example_news_crawler()
    except Exception as e:
        print(f"新闻爬虫示例失败：{e}")

    print("\n" + "=" * 60)
    print("示例运行完成")
    print("=" * 60)


if __name__ == "__main__":
    main()
