# Environment Layer 环境层 - 完成说明

## 已实现功能

### 1. 数据源适配器 (Data Adapters)

| 适配器 | 状态 | 功能 |
|--------|------|------|
| TushareAdapter | 完成 | K 线、财务、资金流向、北向资金、新闻 |
| BaostockAdapter | 完成 | K 线数据（备用） |
| SinaAdapter | 完成 | 实时行情、Level2 盘口 |

**特性**:
- 统一的接口基类 `BaseAdapter`
- 股票代码验证（A 股格式）
- QPS 限流（防止 API 超限）
- 自动重试机制

### 2. 市场规则引擎 (Market Rules Engine)

**文件**: `src/environment/market_rules.py`

**功能**:
- 板块识别（主板/科创板/创业板/ST）
- 涨跌停限制查询
- 交易时间判断
- 集合竞价时间判断
- 市场状态查询
- 交易日历处理

**测试覆盖**: 8 个测试用例，全部通过

### 3. 事件总线 (Event Bus)

**文件**: `src/environment/event_bus.py`

**功能**:
- 事件类型定义（价格/成交量/新闻/情绪等）
- 订阅/发布模式
- 事件过滤器
- 异步事件总线（用于 FastAPI）
- 事件检测器（价格异动、成交量异动、涨跌停检测）

**测试覆盖**: 6 个测试用例，全部通过

### 4. 数据源管理器 (Data Source Manager)

**文件**: `src/environment/data_manager.py`

**功能**:
- 多数据源统一管理
- 故障转移（主数据源失败自动切换备用）
- 缓存机制（减少 API 调用）
- 实时行情优先使用 Sina

### 5. 新闻适配器 (News Adapters)

**文件**: `src/environment/adapters/cls_adapter.py`, `src/environment/adapters/century21_adapter.py`

**功能**:
- 财联社电报快讯（7x24 小时）
- 21 世纪经济报道深度新闻
- 从网页 HTML 中解析数据（绕过 API 限制）

**特性**:
- 自动限流（防止被封 IP）
- 无需额外依赖
- 支持按股票代码过滤新闻

---

## 目录结构

```
src/environment/
├── __init__.py              # 模块导出
├── adapters/
│   ├── base.py              # 适配器基类
│   ├── tushare_adapter.py   # Tushare 适配器
│   ├── baostock_adapter.py  # Baostock 适配器
│   ├── sina_adapter.py      # 新浪财经适配器
│   ├── qq_adapter.py        # 腾讯财经适配器
│   ├── cls_adapter.py       # 财联社适配器
│   ├── century21_adapter.py # 21 世纪经济报道适配器
│   ├── eastmoney_adapter.py # 东方财富适配器
│   ├── cninfo_adapter.py    # 巨潮资讯适配器
│   └── xueqiu_adapter.py    # 雪球适配器
├── market_rules.py          # 市场规则引擎
├── event_bus.py             # 事件总线
└── data_manager.py          # 数据源管理器
```

---

## 测试覆盖率

```
tests/integration/
├── test_adapters.py         # 适配器测试 (5 个用例)
├── test_market_rules.py     # 市场规则测试 (8 个用例)
├── test_event_bus.py        # 事件总线测试 (6 个用例)
└── test_data_manager.py     # 数据管理器测试 (6 个用例)

tests/unit/
├── test_ma_indicator.py     # MA 指标测试 (3 个用例)
└── test_technical_agent.py  # Agent 测试 (3 个用例)

总计：31 个测试用例，全部通过
```

---

## 使用示例

### 1. 数据源管理器

```python
from src.environment import DataSourceManager

config = {
    "data_sources": {
        "tushare": {"token": "your_token", "qps_limit": 5},
        "sina": {"enabled": True},
    }
}

manager = DataSourceManager(config)
manager.initialize()

# 获取实时行情
quote = manager.get_realtime_quote("000001.SZ")

# 获取 K 线数据
kline = manager.get_kline("000001.SZ", "daily", start, end)

# 获取资金流向
flow = manager.get_capital_flow("000001.SZ", days=10)
```

### 2. 市场规则引擎

```python
from src.environment import MarketRulesEngine

engine = MarketRulesEngine()

# 判断板块
board = engine.get_board_type("688001.SH")  # BoardType.STAR

# 获取涨跌停限制
limit = engine.get_price_limit("688001.SH")  # 0.20 (20%)

# 判断是否交易时间
is_trading = engine.is_trading_time()

# 获取市场状态
status = engine.get_market_status()
```

### 3. 事件总线

```python
from src.environment import EventBus, EventType, EventDetector

bus = EventBus()
detector = EventDetector(bus)

# 订阅事件
def on_price_spike(event):
    print(f"价格异动：{event.data['symbol']}")

bus.subscribe([EventType.PRICE_SPIKE], on_price_spike)
bus.start()

# 检测价格异动
detector.check_price_spike("000001.SZ", 10.5, 10.0)  # 5% 涨幅
```

### 4. 新闻获取

```python
from src.environment import DataSourceManager

config = {
    "data_sources": {
        "cls": {"enabled": True},
        "21century": {"enabled": True},
    }
}

manager = DataSourceManager(config)
manager.initialize()

# 获取新闻
news_list = manager.get_news(symbol="000001.SZ", limit=20)

for news in news_list:
    print(f"[{news['source']}] {news['content'][:50]}...")
```

---

## 下一步建议

环境层已经完成核心功能，后续可以考虑：

1. **更多数据源**: 添加更多财经媒体适配器
2. **Level2 数据**: 完善付费 Level2 数据源接入
3. **WebSocket 实时推送**: 实现实时行情推送
4. **数据持久化**: 将 K 线数据存储到本地数据库
5. **舆情分析**: 添加 NLP 情感分析能力

---

## 依赖安装

```bash
pip install -r requirements.txt
```

主要依赖：
- pandas, numpy - 数据处理
- requests - HTTP 请求
- tushare - Tushare 数据源（可选，付费）
- baostock - Baostock 数据源（免费）

---

## 运行测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行环境层测试
pytest tests/integration/test_market_rules.py -v
pytest tests/integration/test_event_bus.py -v
pytest tests/integration/test_data_manager.py -v
pytest tests/integration/test_adapters.py -v

# 运行示例
python scripts/env_example.py
```
