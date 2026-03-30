# Environment Layer 环境层设计文档

## 1. 概述

### 1.1 职责
Environment Layer（环境层）是 TradingAgent 系统的最底层，负责：
- 提供统一的数据访问接口，屏蔽底层数据源差异
- 处理 A 股市场规则约束（交易时间、涨跌停、T+1 等）
- 管理实时数据流和事件订阅
- 爬取和聚合财经新闻

### 1.2 设计原则
1. **接口统一**：所有数据源通过统一接口访问
2. **故障转移**：主数据源失败自动切换备用源
3. **缓存优化**：减少重复 API 调用
4. **限流保护**：防止被数据源封禁

---

## 2. 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                    Environment Layer                         │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐   │
│  │              DataSourceManager                       │   │
│  │         (数据源管理器 - 统一管理/缓存/故障转移)        │   │
│  └─────────────────────────────────────────────────────┘   │
│                             │                               │
│           ┌─────────────────┼─────────────────┐            │
│           ▼                 ▼                 ▼            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Tushare    │  │   Baostock   │  │     Sina     │     │
│  │   Adapter    │  │   Adapter    │  │   Adapter    │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐ │
│  │              MarketRulesEngine                        │ │
│  │          (市场规则引擎 - 板块/涨跌停/交易时间)          │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐ │
│  │                  EventBus                             │ │
│  │      (事件总线 - 订阅/发布/事件检测)                   │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐ │
│  │               NewsCrawler                             │ │
│  │    (新闻爬虫 - 新浪/财联社/21 世纪经济报道)             │ │
│  └──────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────┘
```

---

## 3. 核心组件

### 3.1 数据源适配器 (Data Adapters)

#### 3.1.1 基类定义

```python
class BaseAdapter(ABC):
    """数据源适配器基类"""

    @abstractmethod
    def connect(self) -> bool:
        """连接到数据源"""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """断开连接"""
        pass

    @abstractmethod
    def get_kline(symbol, timeframe, start, end) -> pd.DataFrame:
        """获取 K 线数据"""
        pass

    @abstractmethod
    def get_financials(symbol, report_type) -> Dict:
        """获取财务数据"""
        pass

    @abstractmethod
    def get_capital_flow(symbol, days) -> Dict:
        """获取资金流向"""
        pass

    @abstractmethod
    def get_news(symbol, start, end) -> List[Dict]:
        """获取新闻数据"""
        pass
```

#### 3.1.2 适配器实现

| 适配器 | 数据源 | 类型 | 功能 |
|--------|--------|------|------|
| `TushareAdapter` | Tushare Pro | 付费 | K 线、财务、资金流向、北向资金 |
| `BaostockAdapter` | Baostock | 免费 | K 线数据（备用） |
| `SinaAdapter` | 新浪财经 | 免费 | 实时行情、Level2 盘口 |

#### 3.1.3 Tushare Adapter 特性

```python
class TushareAdapter(BaseAdapter):
    """Tushare Pro 数据源适配器"""

    # QPS 限流
    def _rate_limit(self):
        min_interval = 1.0 / self.qps_limit  # 默认 5 次/秒
        ...

    # 自动重试
    def _retry_request(self, func, *args, **kwargs):
        for i in range(self.retry_times):  # 默认重试 3 次
            try:
                self._rate_limit()
                return func(*args, **kwargs)
            except Exception as e:
                time.sleep(1 * (i + 1))  # 指数退避

    # 支持的数据类型
    - get_kline(): 日线/周线/分钟线
    - get_financials(): 三大财务报表
    - get_capital_flow(): 个股资金流向
    - get_northbound_flow(): 北向资金持股
    - get_realtime_quote(): 实时行情
    - get_stock_list(): 股票列表
    - get_trade_calendar(): 交易日历
```

---

### 3.2 市场规则引擎 (Market Rules Engine)

```python
class MarketRulesEngine:
    """市场规则引擎"""

    # 板块类型
    BoardType.MAIN       # 主板 (10% 涨跌停)
    BoardType.STAR       # 科创板 (20% 涨跌停)
    BoardType.CHINEXT    # 创业板 (20% 涨跌停)
    BoardType.ST         # ST 股 (5% 涨跌停)

    # 核心方法
    def get_board_type(symbol: str) -> BoardType:
        """判断股票所属板块"""

    def get_price_limit(symbol: str) -> float:
        """获取涨跌停限制"""

    def is_trading_time(check_time: datetime) -> bool:
        """判断是否为交易时间"""

    def is_call_auction_time(check_time: datetime) -> bool:
        """判断是否为集合竞价时间"""

    def get_market_status() -> Dict:
        """获取当前市场状态"""
```

#### 3.2.1 板块识别规则

| 代码前缀 | 板块 | 代码示例 |
|---------|------|---------|
| 600/601/603/605 | 主板 | 600036.SH |
| 000/001/002/003 | 主板 | 000001.SZ |
| 688 | 科创板 | 688001.SH |
| 300/301 | 创业板 | 300001.SZ |

#### 3.2.2 交易时间规则

```
交易日：周一至周五（节假日除外）

集合竞价：09:15 - 09:25
早盘连续竞价：09:30 - 11:30
午盘连续竞价：13:00 - 15:00
```

---

### 3.3 事件总线 (Event Bus)

#### 3.3.1 事件类型

```python
class EventType(Enum):
    # 市场事件
    MARKET_OPEN = "market_open"
    MARKET_CLOSE = "market_close"
    CALL_AUCTION = "call_auction"

    # 价格事件
    PRICE_UPDATE = "price_update"
    PRICE_SPIKE = "price_spike"      # 价格异动 (±3%)
    PRICE_LIMIT = "price_limit"      # 涨跌停

    # 成交量事件
    VOLUME_SPIKE = "volume_spike"    # 成交量异动 (2 倍均量)
    LARGE_ORDER = "large_order"      # 大单

    # 资金事件
    NORTHBOUND_INFLOW = "northbound_inflow"
    NORTHBOUND_OUTFLOW = "northbound_outflow"

    # 新闻事件
    BREAKING_NEWS = "breaking_news"
    ANNOUNCEMENT = "announcement"

    # 情绪事件
    SENTIMENT_SHIFT = "sentiment_shift"
    SOCIAL_BUZZ = "social_buzz"
```

#### 3.3.2 订阅/发布模式

```python
class EventBus:
    """事件总线"""

    def subscribe(event_types, callback, filters=None) -> Subscription:
        """订阅事件"""

    def unsubscribe(subscription) -> None:
        """取消订阅"""

    def publish(event) -> None:
        """发布事件"""

    def start() -> None:
        """启动事件处理线程"""

    def stop() -> None:
        """停止事件处理"""
```

#### 3.3.3 事件检测器

```python
class EventDetector:
    """事件检测器"""

    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus
        self._price_threshold = 0.03   # 3% 价格异动
        self._volume_threshold = 2.0   # 2 倍成交量异动

    def check_price_spike(symbol, current_price, prev_price):
        """检测价格异动"""

    def check_volume_spike(symbol, current_volume, avg_volume):
        """检测成交量异动"""

    def check_price_limit(symbol, current_price, prev_close, limit_rate):
        """检测涨跌停"""
```

---

### 3.4 数据源管理器 (Data Source Manager)

```python
class DataSourceManager:
    """数据源管理器"""

    def __init__(self, config: Dict):
        self._adapters: Dict[str, BaseAdapter] = {}
        self._cache: Dict[str, Any] = {}
        self._cache_timestamp: Dict[str, datetime] = {}

    def initialize() -> bool:
        """初始化所有数据源"""

    def get_kline(symbol, timeframe, start, end, use_cache=True) -> pd.DataFrame:
        """获取 K 线数据（支持故障转移）"""
        # 1. 检查缓存
        # 2. 尝试主数据源
        # 3. 失败则尝试备用数据源

    def get_realtime_quote(symbol, use_cache=False) -> Dict:
        """获取实时行情（优先使用 Sina）"""

    def clear_cache(key_pattern=None) -> None:
        """清除缓存"""
```

#### 3.4.1 缓存策略

| 数据类型 | 缓存 TTL | 说明 |
|---------|---------|------|
| 实时行情 | 10 秒 | 快速变化 |
| K 线数据 | 5 分钟 | 相对稳定 |
| 资金流向 | 1 小时 | 日级更新 |
| 财务数据 | 24 小时 | 季度更新 |

#### 3.4.2 故障转移逻辑

```
请求 K 线数据
    │
    ▼
┌─────────────┐
│ 检查缓存    │ ───► 缓存有效 ───► 返回缓存
└─────────────┘
    │ 缓存失效
    ▼
┌─────────────┐
│ 尝试 Tushare │ ───► 成功 ───► 缓存并返回
└─────────────┘
    │ 失败
    ▼
┌─────────────┐
│ 尝试 Baostock│ ───► 成功 ───► 缓存并返回
└─────────────┘
    │ 失败
    ▼
返回空 DataFrame
```

---

### 3.5 新闻爬虫 (News Crawler)

#### 3.5.1 爬虫架构

```python
class NewsCrawler(ABC):
    """新闻爬虫基类"""

    def _rate_limit():
        """限流（防止被封 IP）"""

    def fetch(url) -> str:
        """获取网页内容"""

    def parse(html) -> List[Dict]:
        """解析网页内容"""
```

#### 3.5.2 具体实现

| 爬虫 | 数据源 | 特点 |
|-----|--------|------|
| `SinaNewsCrawler` | 新浪财经 | 首页新闻、个股新闻 |
| `CLSCrawler` | 财联社 | 电报快讯、7x24 小时 |
| `EBCrawler` | 21 世纪经济报道 | 深度财经新闻 |
| `CompositeNewsCrawler` | 聚合 | 多来源聚合 + 情感分析 |

#### 3.5.3 情感分析

```python
def _detect_sentiment(content: str) -> str:
    """简单情感检测"""
    positive_words = ["上涨", "大涨", "利好", "增长", "突破", "创新高"]
    negative_words = ["下跌", "大跌", "利空", "下滑", "暴跌", "创新低"]

    pos_count = sum(1 for word in positive_words if word in content)
    neg_count = sum(1 for word in negative_words if word in content)

    if pos_count > neg_count:
        return "positive"
    elif neg_count > pos_count:
        return "negative"
    return "neutral"
```

---

## 4. 接口定义

### 4.1 环境层对外接口

```python
class Environment(Protocol):
    """环境层对外接口"""

    # 行情数据
    def get_kline(symbol: str, timeframe: str, start: datetime, end: datetime) -> pd.DataFrame
    def get_realtime_quote(symbol: str) -> Dict[str, Any]
    def get_level2_quote(symbol: str) -> Dict[str, Any]

    # 基本面数据
    def get_financials(symbol: str, report_type: str) -> Dict[str, Any]

    # 资金流向
    def get_capital_flow(symbol: str, days: int) -> Dict[str, Any]
    def get_northbound_flow(symbol: str, days: int) -> Dict[str, Any]

    # 新闻数据
    def get_news(symbol: str, start: datetime, end: datetime) -> List[Dict]

    # 市场规则
    def is_trading_time() -> bool
    def get_market_status() -> Dict
    def get_price_limit(symbol: str) -> float

    # 事件订阅
    def subscribe_event(event_type: str, callback: Callable) -> Subscription
```

---

## 5. 使用示例

### 5.1 获取实时行情

```python
from src.environment import DataSourceManager

config = {
    "data_sources": {
        "tushare": {"token": "YOUR_TOKEN", "qps_limit": 5},
        "sina": {"enabled": True},
    }
}

manager = DataSourceManager(config)
manager.initialize()

# 获取实时行情
quote = manager.get_realtime_quote("000001.SZ")
print(f"当前价：{quote['close']}")
print(f"成交量：{quote['volume']}")

# 获取 Level2 盘口
if 'sina' in manager.get_available_sources():
    sina = manager._adapters['sina']
    level2 = sina.get_level2_quote("000001.SZ")
    print(f"买一：{level2['bid1']['price']} x {level2['bid1']['volume']}")
    print(f"卖一：{level2['ask1']['price']} x {level2['ask1']['volume']}")
```

### 5.2 市场状态检查

```python
from src.environment import MarketRulesEngine

engine = MarketRulesEngine()

# 检查是否交易时间
if engine.is_trading_time():
    print("当前是交易时间")
else:
    status = engine.get_market_status()
    print(f"下次开盘：{status['next_open']}")

# 获取涨跌停限制
limit = engine.get_price_limit("688001.SH")
print(f"科创板涨跌停：{limit * 100}%")
```

### 5.3 事件订阅

```python
from src.environment import EventBus, EventType, EventDetector

bus = EventBus()

# 订阅价格异动事件
def on_price_alert(event):
    symbol = event.data.get('symbol')
    change = event.data.get('change_percent', 0) * 100
    print(f"价格异动：{symbol} {change:.2f}%")

bus.subscribe([EventType.PRICE_SPIKE], on_price_alert)
bus.start()

# 创建检测器
detector = EventDetector(bus)

# 检测价格（模拟）
detector.check_price_spike("000001.SZ", 10.5, 10.0)  # 5% 涨幅

# 保持运行
import time
time.sleep(1)
bus.stop()
```

### 5.4 新闻爬取

```python
from src.environment import CompositeNewsCrawler, SinaNewsCrawler, CLSCrawler

# 创建组合爬虫
crawler = CompositeNewsCrawler()
crawler.add_crawler(SinaNewsCrawler({"crawl_delay": 1.0}))
crawler.add_crawler(CLSCrawler({"crawl_delay": 2.0}))

# 获取新闻
news_list = crawler.get_all_news(symbol="000001.SZ", limit_per_source=10)

# 情感摘要
summary = crawler.get_sentiment_summary(news_list)
print(f"总体情感：{summary['overall']}")
print(f"正面：{summary['positive']}, 中性：{summary['neutral']}, 负面：{summary['negative']}")
```

---

## 6. 测试

### 6.1 运行测试

```bash
# 运行所有环境层测试
pytest tests/integration/test_market_rules.py -v
pytest tests/integration/test_event_bus.py -v
pytest tests/integration/test_data_manager.py -v
pytest tests/integration/test_adapters.py -v

# 运行示例
python scripts/env_example.py
```

### 6.2 测试覆盖

| 模块 | 测试用例数 | 状态 |
|-----|-----------|------|
| Market Rules | 8 | ✅ 通过 |
| Event Bus | 6 | ✅ 通过 |
| Data Manager | 6 | ✅ 通过 |
| Adapters | 5 | ✅ 通过 |
| **总计** | **25** | **✅ 全部通过** |

---

## 7. 配置说明

### 7.1 数据源配置

```yaml
data_sources:
  primary: tushare
  fallback: baostock

  realtime:
    - sina
    - qq

  level2:
    - eastmoney
    - sina

  sentiment:
    - sina
    - cls
    - 21jingji

  tushare:
    token: "${TUSHARE_TOKEN}"
    qps_limit: 5
    retry_times: 3

  sina:
    enabled: true

  eastmoney:
    enabled: true
    crawl_delay: 1s  # 避免反爬
```

### 7.2 环境变量

```bash
# .env 文件
TUSHARE_TOKEN=your_tushare_token
ANTHROPIC_API_KEY=your_anthropic_key
```

---

## 8. 依赖项

```txt
# 核心依赖
pandas>=2.0.0
numpy>=1.24.0
requests>=2.31.0

# HTML 解析
beautifulsoup4>=4.12.0
lxml>=4.9.0

# 数据源（可选）
tushare>=1.2.0
baostock>=0.8.8
```

---

## 9. 注意事项

### 9.1 API 限流

| 数据源 | 限制 | 解决方案 |
|-------|------|---------|
| Tushare | 根据积分等级 | 内置 QPS 限流 |
| Sina | 未知 | 请求间隔 1s |
| 财联社 | 未知 | 请求间隔 2s |

### 9.2 数据准确性

- **实时行情**：Sina 数据可能有 1-2 秒延迟
- **Level2**：免费数据源有 15 分钟延迟
- **财务数据**：以 Tushare 为准，建议盘后更新

### 9.3 法律风险

- 新闻爬虫仅用于个人学习
- 控制爬取频率，避免影响对方服务器
- 不要将爬取数据用于商业用途

---

## 10. 扩展指南

### 10.1 添加新数据源

1. 创建新的 Adapter 类继承 `BaseAdapter`
2. 实现所有抽象方法
3. 在 `DataSourceManager` 中注册

```python
# 示例：添加东方财富适配器
class EastMoneyAdapter(BaseAdapter):
    def connect(self) -> bool:
        ...

    def get_kline(...) -> pd.DataFrame:
        ...

    # 其他方法...

# 注册
manager.register_adapter("eastmoney", EastMoneyAdapter(config))
```

### 10.2 添加新事件类型

1. 在 `EventType` 枚举中添加
2. 创建相应的检测逻辑
3. 通知上层可以使用

```python
class EventType(Enum):
    # 新增事件
    ANALYST_UPGRADE = "analyst_upgrade"  # 分析师上调评级
```

---

## 11. 故障排查

### 11.1 常见问题

| 问题 | 原因 | 解决方案 |
|-----|------|---------|
| Tushare 连接失败 | Token 无效 | 检查 .env 配置 |
| Sina 行情为空 | 股票代码错误 | 检查格式 (000001.SZ) |
| 爬虫被反爬 | 频率过高 | 增加 crawl_delay |
| 缓存不更新 | TTL 过长 | 调用 clear_cache() |

### 11.2 日志调试

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# 查看详细日志
manager = DataSourceManager(config)
manager.initialize()  # 会输出连接和数据获取日志
```

---

## 12. 性能指标

| 指标 | 目标值 | 当前值 |
|-----|--------|--------|
| 实时行情响应时间 | < 500ms | ~200ms |
| K 线数据响应时间 | < 2s | ~1s |
| 新闻爬取响应时间 | < 5s | ~3s |
| 缓存命中率 | > 50% | ~70% |

---

**文档版本**: v1.0
**最后更新**: 2026-03-29
**维护者**: TradingAgent Team
