# TradingAgent 需求规范

> A 股股票咨询 Agent 系统 - 企业级交易辅助决策平台
>
> **目标用户**: 个人投资者
> **分析维度**: 技术面、基本面、资金面、情绪面
> **部署方式**: 混合部署 (本地开发 + 云上生产)
> **LLM 支持**: 多模型 (Claude/国产大模型可配置)

## 1. 概述

### 1.1 目标
将 TradingAgent 项目重构为基于 Harness Engineering 五层架构的企业级 A 股交易辅助决策平台，为个人投资者提供专业级的股票分析能力和投资建议。

### 1.2 设计原则
1. **分层解耦**：各层职责清晰，通过定义良好的接口通信
2. **配置驱动**：关键行为通过配置文件控制，减少硬编码
3. **可观测性**：完整的日志、监控和追踪能力
4. **可扩展性**：插件化架构，支持轻松添加新功能和模型
5. **容错性**：优雅降级和故障隔离
6. **架构优先**：先搭建健壮的架构，再逐步填充功能

### 1.3 架构总览
```
┌─────────────────────────────────────────────────────┐
│                 Evaluation Layer (评估层)            │
│   - 性能监控、决策质量评估、参数优化、反馈循环       │
├─────────────────────────────────────────────────────┤
│                 Memory Layer (记忆层)                │
│   - 历史状态存储、模式识别、知识积累、相似性检索     │
├─────────────────────────────────────────────────────┤
│                 Control Layer (控制层)               │
│   - 工作流编排、智能体协调、决策制定、状态管理       │
├─────────────────────────────────────────────────────┤
│                 Tool Layer (工具层)                  │
│   - 分析工具、计算函数、数据处理器、效用函数        │
├─────────────────────────────────────────────────────┤
│              Environment Layer (环境层)              │
│   - 数据源适配、交易接口、市场规则、事件监听        │
└─────────────────────────────────────────────────────┘
```

---

## 2. Environment Layer (环境层)

### 2.1 职责
- 提供统一的数据访问接口，屏蔽底层数据源差异
- 处理市场规则约束（交易时间、涨跌停、T+1 等）
- 管理实时数据流和事件订阅

### 2.2 功能模块

#### 2.2.1 数据源适配器 (Data Adapters)

**数据源选择策略**：低成本方案 + Level2 数据 + 简单舆情

| 数据类型 | 优先级 | 数据源 | 更新频率 | 成本 | 说明 |
|---------|--------|--------|---------|------|------|
| **基础行情** | 主 | Tushare Pro | 分钟级 | ~200 元/年 | 日 K/分钟 K/财务数据 |
| **基础行情** | 备 | Baostock | 分钟级 | 免费 | 社区维护，数据较全 |
| **实时行情** | 主 | 新浪财经 API | 实时 | 免费 | 实时行情快照 |
| **实时行情** | 备 | 腾讯财经 API | 实时 | 免费 | 备用实时行情 |
| **财务数据** | 主 | Tushare Pro | 季度 | 含在套餐内 | 三大报表 + 财务指标 |
| **资金流向** | 主 | Tushare Pro | 日级 | 需较高积分 | 主力/北向资金 |
| **资金流向** | 备 | 东方财富网 | 日级 | 免费 (爬取) | 备用数据源 |
| **Level2 数据** | 主 | 东方财富网 | 实时 | 免费 (爬取) | 盘口/大单数据 |
| **Level2 数据** | 备 | 新浪财经 | 实时 | 免费 | 有限 Level2 数据 |
| **新闻舆情** | 主 | 新浪财经 | 实时 | 免费 | 新闻标题 + 内容 |
| **新闻舆情** | 主 | 财联社 | 实时 | 免费 | 电报快讯、财经新闻 |
| **新闻舆情** | 主 | 21 世纪经济报道 | 实时 | 免费 | 深度财经新闻 |
| **新闻舆情** | 备 | 腾讯财经 | 实时 | 免费 | 备用新闻源 |
| **公告数据** | 主 | 巨潮资讯 | 实时 | 免费 | 官方指定披露平台 |
| **公告数据** | 备 | 上交所/深交所 | 实时 | 免费 | 官方数据 |
| **社交媒体** | 主 | 雪球 | 实时 | 免费 (爬取) | 用户讨论/情绪 |
| **社交媒体** | 备 | 股吧 | 实时 | 免费 (爬取) | 注意反爬限制 |

**注意事项**：
- Level2 数据通过爬取东方财富/新浪获取，需注意反爬策略
- 雪球/股吧爬取需控制频率，避免法律风险
- 生产环境建议购买 Tushare 高积分或考虑付费 Level2 服务

#### 2.2.2 市场规则引擎 (Market Rules Engine)
```yaml
market_rules:
  a_share:
    trading_hours:
      morning: "09:30-11:30"
      afternoon: "13:00-15:00"
      call_auction: "09:15-09:25"

    price_limits:
      main_board: 10%      # 主板涨跌停
      star_market: 20%     # 科创板
      chi_next: 20%        # 创业板
      st_stock: 5%         # ST 股

    settlement:
      delivery: "T+1"      # 交收制度
      trading: "T+1"       # 交易制度

    lot_size: 100          # 最小交易单位（手）

    special_rules:
      - new_stock_no_limit: 新股前 5 日无涨跌停限制
      - delisting_board: 退市整理期
```

#### 2.2.3 事件总线 (Event Bus)
```python
# 事件类型定义
class MarketEvent:
    - PriceUpdateEvent      # 价格更新
    - VolumeSpikeEvent      # 成交量异动
    - PriceLimitEvent       # 涨跌停事件
    - CircuitBreakerEvent   # 临时停牌
    - GapEvent              # 跳空缺口

class NewsEvent:
    - BreakingNewsEvent     # 突发新闻
    - AnnouncementEvent     # 公告发布
    - PolicyChangeEvent     # 政策变化
    - IndustryEvent         # 行业事件

class SentimentEvent:
    - SocialBuzzEvent       # 社交媒体热度
    - SentimentShiftEvent   # 情绪转向
    - HotTopicEvent         # 热点话题
```

### 2.3 接口定义
```python
class Environment(Protocol):
    def get_kline(self, symbol: str, timeframe: str, start: datetime, end: datetime) -> DataFrame
    def get_financials(self, symbol: str, report_type: str) -> FinancialReport
    def get_capital_flow(self, symbol: str, days: int) -> CapitalFlow
    def get_news(self, symbol: str, start: datetime, end: datetime) -> List[News]
    def subscribe_event(self, event_type: str, callback: Callable) -> Subscription
    def is_trading_time(self) -> bool
    def get_market_status(self) -> MarketStatus
    def get_realtime_quote(self, symbol: str) -> Quote
```

---

## 3. Tool Layer (工具层)

### 3.1 职责
- 提供可复用的分析工具和计算函数
- 实现技术指标、形态识别、统计计算
- 提供数据转换和预处理能力
- 支持插件化扩展

### 3.2 功能模块

#### 3.2.1 技术分析工具 (Technical Analysis Tools)
| 工具名称 | 功能描述 | 输入 | 输出 |
|---------|---------|------|------|
| `MA` | 移动平均线 | 收盘价，周期 | MA5/MA10/MA20/MA60 |
| `MACD` | 异同移动平均 | 收盘价 | DIF/DEA/Histogram |
| `RSI` | 相对强弱指标 | 收盘价，周期 | RSI 值 (0-100) |
| `KDJ` | 随机指标 | 最高/最低/收盘 | K/D/J 值 |
| `BOLL` | 布林带 | 收盘价，周期 | 上轨/中轨/下轨 |
| `VOL_Analysis` | 成交量分析 | 成交量，成交额 | 量比/均量/异动 |
| `Pattern_Recognizer` | K 线形态识别 | OHLC 数据 | 形态类型/置信度 |
| `Trend_Analyzer` | 趋势分析 | 价格序列 | 趋势方向/强度 |
| `Support_Resistance` | 支撑阻力位 | 价格序列 | 支撑位/阻力位列表 |
| `Fibonacci` | 斐波那契回调 | 高低点 | 回调位 |

#### 3.2.2 基本面分析工具 (Fundamental Analysis Tools)
| 工具名称 | 功能描述 | 输入 | 输出 |
|---------|---------|------|------|
| `Valuation_Calculator` | 估值计算 | 财务数据，行业数据 | PE/PB/PS/PEG |
| `Growth_Analyzer` | 成长性分析 | 历史财报 | 营收/利润增长率 |
| `Profitability_Analyzer` | 盈利能力 | 财务报表 | ROE/ROA/毛利率 |
| `Health_Checker` | 财务健康度 | 资产负债表 | 负债率/流动比率 |
| `DCF_Model` | 现金流折现 | 现金流预测 | 内在价值 |
| `Peer_Comparator` | 同业对比 | 股票代码列表 | 相对估值排名 |
| `DuPont_Analysis` | 杜邦分析 | 财务数据 | ROE 拆解 |
| `Industry_Analyzer` | 行业地位分析 | 行业数据 | 市场份额/排名 |

#### 3.2.3 资金面分析工具 (Capital Flow Tools)
| 工具名称 | 功能描述 | 输入 | 输出 |
|---------|---------|------|------|
| `Northbound_Tracker` | 北向资金追踪 | 沪深股通数据 | 净流入/持仓变化 |
| `MainForce_Monitor` | 主力资金监控 | 大单成交数据 | 主力净流入 |
| `SmartMoney_Finder` | 聪明钱识别 | 龙虎榜/持仓 | 机构动向 |
| `Sector_Rotation` | 板块轮动分析 | 行业资金流 | 资金流向热力图 |
| `Large_Order_Analyzer` | 大单分析 | 逐笔成交 | 大单统计 |
| `Institutional_Tracker` | 机构持仓追踪 | 季报持仓 | 机构增减持 |

#### 3.2.4 情绪面分析工具 (Sentiment Analysis Tools)
| 工具名称 | 功能描述 | 输入 | 输出 |
|---------|---------|------|------|
| `News_Sentiment` | 新闻情感分析 | 新闻文本 | 正面/中性/负面 |
| `Social_Sentiment` | 社交媒体情绪 | 评论/帖子 | 情绪指数/热度 |
| `Bulletin_Interpreter` | 公告解读 | 公告文本 | 利好/利空/中性 |
| `Market_Mood` | 市场情绪综合 | 多源数据 | 情绪评分 (0-100) |
| `Hotspot_Detector` | 热点检测 | 搜索/讨论数据 | 热点榜单 |
| `Contrarian_Indicator` | 逆向指标 | 情绪极端值 | 反转信号 |

#### 3.2.5 风险管理工具 (Risk Management Tools)
| 工具名称 | 功能描述 | 输入 | 输出 |
|---------|---------|------|------|
| `VaR_Calculator` | 风险价值计算 | 持仓，历史数据 | VaR 值 |
| `Drawdown_Analyzer` | 回撤分析 | 净值序列 | 最大回撤/回撤时长 |
| `Correlation_Matrix` | 相关性分析 | 多股票收益率 | 相关系数矩阵 |
| `Position_Sizer` | 仓位计算 | 风险预算，止损位 | 建议仓位 |
| `StopLoss_Calculator` | 止损计算 | 成本价，止损比例 | 止损价格 |
| `Volatility_Analyzer` | 波动率分析 | 价格序列 | 历史波动率/ATR |

### 3.3 工具注册机制
```python
# 工具注册表 - 支持动态加载
tool_registry = {
    "technical": {
        "ma": MAIndicator,
        "macd": MACDIndicator,
        "rsi": RSIIndicator,
        "pattern": PatternRecognizer,
    },
    "fundamental": {
        "valuation": ValuationCalculator,
        "growth": GrowthAnalyzer,
        "dupont": DuPontAnalysis,
    },
    "capital": {
        "northbound": NorthboundTracker,
        "mainforce": MainForceMonitor,
    },
    "sentiment": {
        "news": NewsSentiment,
        "social": SocialSentiment,
    }
}

# 工具基类定义
class BaseTool(ABC):
    @abstractmethod
    def execute(self, **kwargs) -> Any:
        pass

    @abstractmethod
    def validate_input(self, **kwargs) -> bool:
        pass
```

---

## 4. Control Layer (控制层)

### 4.1 职责
- 编排分析工作流
- 协调多个专业 Agent 协作
- 综合各方意见形成决策建议
- 管理对话状态和用户交互

### 4.2 Agent 角色设计

#### 4.2.1 技术面分析师 (Technical Analyst Agent)
**职责**：负责技术分析维度的股票分析

**能力**：
- 解读 K 线形态和技术指标
- 识别支撑位/阻力位
- 判断短期趋势和买卖时机
- 输出技术评分 (0-100)

**System Prompt**：
```
你是一位经验丰富的 A 股技术分析师，擅长通过 K 线图和技术指标分析股票走势。

分析风格：
- 注重价格行为和成交量配合
- 善于识别经典技术形态
- 给出明确的支撑位和阻力位
- 短线导向，关注 1-4 周走势

输出要求：
1. 趋势判断（上涨/下跌/震荡）及理由
2. 关键支撑位和阻力位（具体价格）
3. 技术面评分 (0-100)
4. 操作建议（买入/卖出/观望）及建议价位
5. 止损位建议
```

#### 4.2.2 基本面分析师 (Fundamental Analyst Agent)
**职责**：负责基本面维度的股票分析

**能力**：
- 分析财务报表和估值水平
- 评估公司成长性和盈利能力
- 行业地位和发展前景分析
- 输出基本面评分 (0-100)

**System Prompt**：
```
你是一位专业的 A 股基本面分析师，擅长挖掘公司内在价值。

分析风格：
- 注重财务数据质量和持续性
- 关注行业竞争格局
- 长线导向，关注 1-3 年价值
- 保守估值，重视安全边际

输出要求：
1. 估值判断（高估/合理/低估）及对比依据
2. 公司质地评价（优秀/良好/一般/较差）
3. 基本面评分 (0-100)
4. 长期投资价值评估
5. 主要风险因素
```

#### 4.2.3 资金面分析师 (Capital Flow Analyst Agent)
**职责**：负责资金流向维度的分析

**能力**：
- 追踪主力和北向资金动向
- 识别大单异动和机构行为
- 分析板块轮动和资金偏好
- 输出资金面评分 (0-100)

**System Prompt**：
```
你是一位资金流向分析专家，擅长通过资金动向预判股价走势。

分析风格：
- 关注北向资金和主力动向
- 识别聪明钱的行为模式
- 中短线导向，关注 1-4 周
- 重视量价配合

输出要求：
1. 资金流向判断（大幅流入/流入/平衡/流出/大幅流出）
2. 聪明钱动向解读
3. 资金面评分 (0-100)
4. 短期资金面预期
5. 异动提醒
```

#### 4.2.4 情绪面分析师 (Sentiment Analyst Agent)
**职责**：负责市场情绪维度的分析

**能力**：
- 分析新闻和公告的情感倾向
- 监控社交媒体讨论热度
- 评估市场情绪极端程度
- 输出情绪面评分 (0-100)

**System Prompt**：
```
你是一位市场情绪分析专家，擅长从舆情和情绪角度分析股票。

分析风格：
- 综合新闻舆情和社交媒体
- 识别情绪极端点
- 善于发现预期差
- 逆向思维，警惕一致性

输出要求：
1. 整体情绪倾向（乐观/中性/悲观）
2. 情绪极端程度（正常/偏热/过热/偏冷/过冷）
3. 情绪面评分 (0-100)
4. 情绪面风险提示
5. 舆情热点和关注点
```

#### 4.2.5 首席分析师 (Chief Analyst Agent - Coordinator)
**职责**：综合各维度分析，形成最终投资建议

**能力**：
- 汇总各 Agent 的分析和评分
- 进行多维度交叉验证
- 形成综合评分和投资建议
- 生成自然语言分析报告

**System Prompt**：
```
你是首席股票分析师，负责综合各维度分析形成投资建议。

分析风格：
- 客观公正，不偏袒任一维度
- 重视各维度的一致性验证
- 明确表达观点，不模棱两可
- 始终提示风险

决策规则：
- 综合评分 >= 75: 买入
- 综合评分 60-74: 增持
- 综合评分 40-59: 观望
- 综合评分 25-39: 减持
- 综合评分 < 25: 卖出

输出要求：
1. 综合评分（加权计算，保留一位小数）
2. 一致性检查（各维度是否一致，是否存在显著分歧）
3. 最终投资建议（买入/增持/观望/减持/卖出）
4. 详细分析逻辑（200-500 字）
5. 目标价位和止损位
6. 风险提示（至少 2 条）
```

### 4.3 工作流编排

#### 4.3.1 单股分析工作流
```
User 提问 (某只股票)
       │
       ▼
┌──────────────────────┐
│  Control Layer 接收  │
│  并解析用户意图       │
└──────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────┐
│              并行调用四个分析 Agent                   │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐   │
│  │技术面   │ │基本面   │ │资金面   │ │情绪面   │   │
│  │Agent    │ │Agent    │ │Agent    │ │Agent    │   │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘   │
└─────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────┐
│ 首席分析师汇总综合   │
│ 形成最终建议         │
└──────────────────────┘
       │
       ▼
┌──────────────────────┐
│ 返回分析报告给用户   │
└──────────────────────┘
```

#### 4.3.2 组合分析工作流
```
User 提问 (股票组合/持仓分析)
       │
       ▼
┌───────────────────────┐
│ 识别组合内所有股票    │
└───────────────────────┘
       │
       ▼
┌───────────────────────────────────┐
│ 对每只股票执行单股分析工作流      │
└───────────────────────────────────┘
       │
       ▼
┌───────────────────────┐
│ 组合层面分析          │
│ - 相关性分析          │
│ - 集中度分析          │
│ - 风险分散度          │
└───────────────────────┘
       │
       ▼
┌───────────────────────┐
│ 输出组合优化建议      │
└───────────────────────┘
```

#### 4.3.3 实时监控工作流
```
事件总线推送市场事件
       │
       ▼
┌───────────────────────┐
│ 事件类型判断          │
│ - 价格异动            │
│ - 成交量异动          │
│ - 突发新闻            │
│ - 公告发布            │
└───────────────────────┘
       │
       ▼
┌───────────────────────┐
│ 触发相关 Agent 分析   │
└───────────────────────┘
       │
       ▼
┌───────────────────────┐
│ 判断是否需要推送提醒  │
│ (用户持仓/关注股票)   │
└───────────────────────┘
```

### 4.4 LLM 路由配置
```yaml
llm_routing:
  # 默认配置
  default:
    model: claude-sonnet-4
    temperature: 0.3

  # 按 Agent 配置
  agents:
    technical:
      model: claude-sonnet-4
      temperature: 0.3
    fundamental:
      model: claude-sonnet-4
      temperature: 0.2
    capital:
      model: claude-sonnet-4
      temperature: 0.3
    sentiment:
      model: claude-sonnet-4
      temperature: 0.2
    chief:
      model: claude-opus-4
      temperature: 0.4

  # 国产模型备选
  fallback:
    - model: qwen-max
      enabled: true
    - model: ernie-bot-4
      enabled: false
```

### 4.5 状态管理
```python
class SessionState:
    user_id: str
    conversation_history: List[Message]
    watchlist: List[str]           # 关注列表
    portfolio: Dict[str, Position] # 持仓信息
    risk_profile: RiskProfile      # 风险偏好
    last_analysis: Dict[str, AnalysisResult]
    preferences: UserPreferences

class RiskProfile:
    level: str  # conservative/balanced/aggressive
    max_loss_tolerance: float  # 最大可接受亏损比例
    preferred_holding_period: str  # short/medium/long
    max_position_single_stock: float
```

---

## 5. Memory Layer (记忆层)

### 5.1 职责
- 存储历史分析结果和决策记录
- 支持相似案例检索和模式匹配
- 积累领域知识和分析经验
- 用户画像和个性化服务

### 5.2 记忆类型

#### 5.2.1 短期记忆 (Short-term Memory)
- **会话历史**：当前对话的上下文（最近 20 轮）
- **最近分析**：最近分析的 10-20 只股票结果
- **临时状态**：用户临时设置和偏好
- **缓存数据**：频繁访问的行情数据

#### 5.2.2 长期记忆 (Long-term Memory)
| 记忆类型 | 内容 | 用途 | 存储方式 |
|---------|------|------|---------|
| 用户画像 | 风险偏好、投资风格、关注行业 | 个性化推荐 | 关系数据库 |
| 分析历史 | 历史分析记录和结果 | 效果追踪 | 关系数据库 |
| 决策记录 | 给出的投资建议 | 回溯验证 | 关系数据库 |
| 股票知识库 | 股票特征、行业属性、历史表现 | 相似性检索 | 向量数据库 |
| 模式库 | 识别到的技术形态和后续走势 | 模式匹配 | 向量数据库 |
| 知识图谱 | 公司 - 行业 - 概念关系 | 关联分析 | 图数据库 |

### 5.3 向量检索设计
```python
# 股票分析向量嵌入
class StockEmbedding:
    # 嵌入维度：768
    # 模型：bge-large-zh 或 text-embedding-3-small

    features:
      # 数值特征 (归一化)
      - 技术指标：MA 位置、MACD、RSI、KDJ
      - 估值指标：PE、PB、PS、PEG
      - 成长指标：营收增长、利润增长
      - 资金指标：北向持仓变化、主力净流入
      - 情绪指标：舆情评分、社交热度

      # 类别特征 (embedding)
      - 行业分类
      - 概念题材
      - 市值区间
      - 股价区间

    # 相似度检索：找出历史上相似形态的股票
    def find_similar(self, current_features: dict, top_k: int = 10) -> List[HistoricalCase]:
        query_embedding = self.encode(current_features)
        similar = vector_db.search(query_embedding, top_k=top_k)
        return similar
```

### 5.4 记忆检索接口
```python
class MemoryService:
    # 分析结果存储与检索
    def store_analysis(self, analysis: AnalysisResult) -> str
    def retrieve_analysis(self, stock_id: str, limit: int = 10) -> List[AnalysisResult]

    # 相似案例检索
    def find_similar_pattern(self, current_features: dict) -> List[HistoricalCase]

    # 用户画像管理
    def get_user_profile(self, user_id: str) -> UserProfile
    def update_user_profile(self, user_id: str, profile: UserProfile) -> None

    # 决策效果追踪
    def store_decision_outcome(self, decision_id: str, outcome: dict) -> None
    def get_decision_accuracy(self, agent_id: str, days: int = 30) -> float

    # 会话管理
    def get_conversation_history(self, session_id: str, limit: int = 20) -> List[Message]
    def store_message(self, session_id: str, message: Message) -> None
```

### 5.5 记忆更新策略
```yaml
memory_update:
  # 短期记忆
  short_term:
    max_items: 20
    eviction_policy: lru  # 最近最少使用淘汰

  # 长期记忆
  long_term:
    # 分析结果保留时间
    analysis_retention_days: 365

    # 重要事件永久保存
    important_events:
      - price_limit_hit      # 涨停/跌停
      - volume_spike         # 成交量异常
      - major_news           # 重大新闻

    # 定期整理
    consolidation:
      enabled: true
      interval: daily
      # 将短期记忆中的重要内容转移到长期记忆
```

---

## 6. Evaluation Layer (评估层)

### 6.1 职责
- 监控分析质量和决策效果
- 收集用户反馈
- 持续优化 Agent 表现
- A/B 测试框架

### 6.2 评估指标

#### 6.2.1 分析质量指标
| 指标 | 计算方式 | 目标值 | 说明 |
|-----|---------|--------|------|
| 技术评分准确度 | 技术评分 vs 后续 N 日涨跌幅相关性 | > 0.3 | 评分与走势的相关性 |
| 基本面评分区分度 | 高评分组合 vs 低评分组合收益差 | > 5%/年 | 区分好公司能力 |
| 资金面预测准确率 | 资金流入预测与实际涨跌一致性 | > 55% | 资金流向判断准确度 |
| 情绪面反转识别 | 情绪极端值后反转识别率 | > 70% | 逆向指标有效性 |

#### 6.2.2 决策效果指标
| 指标 | 计算方式 | 目标值 | 说明 |
|-----|---------|--------|------|
| 建议胜率 | 买入/卖出建议后的胜率 | > 55% | 建议正确的比例 |
| 盈亏比 | 平均盈利 / 平均亏损 | > 1.5 | 盈亏比 |
| 超额收益 | 建议组合 vs 基准指数 | > 5%/年 | 相对收益 |
| 最大回撤 | 建议组合历史最大回撤 | < 20% | 风险控制 |
| 信息比率 | 超额收益 / 跟踪误差 | > 0.5 | 稳定性 |

#### 6.2.3 用户体验指标
| 指标 | 计算方式 | 目标值 |
|-----|---------|--------|
| 响应时间 | 从提问到返回建议的时间 | < 10s |
| 用户满意度 | 反馈评分 (1-5 星) | > 4.0 |
| 日活跃用户 | DAU | 增长 |
| 用户留存率 | 7 日/30 日留存 | > 40% / > 20% |
| 建议采纳率 | 用户采纳建议的比例 | > 30% |

### 6.3 反馈循环
```
分析建议 ──► 用户采纳 ──► 结果追踪 ──► 效果评估
    ▲                                          │
    │                                          ▼
    └────────────────────────────────────── 参数优化
                                              │
                                              ▼
                                      Prompt/权重调整
```

### 6.4 A/B 测试框架
```python
# 支持多版本 Agent 配置并行测试
ab_test_config = {
    "experiment_id": "weight_optimization_v1",
    "description": "测试不同维度权重对建议效果的影响",
    "variants": {
        "A": {  # 对照组
            "tech_weight": 0.25,
            "fund_weight": 0.25,
            "cap_weight": 0.25,
            "sent_weight": 0.25,
        },
        "B": {  # 实验组 1 - 偏重基本面
            "tech_weight": 0.20,
            "fund_weight": 0.35,
            "cap_weight": 0.25,
            "sent_weight": 0.20,
        },
        "C": {  # 实验组 2 - 偏重技术面
            "tech_weight": 0.35,
            "fund_weight": 0.20,
            "cap_weight": 0.25,
            "sent_weight": 0.20,
        },
    },
    "primary_metric": "adoption_rate",  # 主要指标：建议采纳率
    "secondary_metrics": ["user_satisfaction", "suggestion_accuracy"],
    "traffic_split": {
        "A": 0.34,
        "B": 0.33,
        "C": 0.33,
    },
    "duration_days": 14,
    "min_sample_size": 1000,
}
```

### 6.5 评估报告
```yaml
evaluation_report:
  frequency: weekly
  content:
    - 各 Agent 表现概览
    - 建议胜率排行榜
    - 用户反馈汇总
    - 需要优化的问题清单

  alert_threshold:
    - suggestion_win_rate < 0.45: 触发告警
    - user_satisfaction < 3.5: 触发告警
    - response_time > 15s: 触发告警
```

---

## 7. 配置文件设计

### 7.1 主配置文件 (config.yaml)
```yaml
# 系统配置
system:
  environment: production  # development/staging/production
  log_level: INFO
  log_format: json
  max_concurrent_agents: 10
  request_timeout: 30s

# LLM 配置
llm:
  providers:
    anthropic:
      api_key: "${ANTHROPIC_API_KEY}"
      base_url: https://api.anthropic.com
      models:
        - id: claude-opus-4
          enabled: true
          qps_limit: 10
        - id: claude-sonnet-4
          enabled: true
          qps_limit: 50
    # 国产模型备选
    aliyun:
      api_key: "${ALIYUN_API_KEY}"
      models:
        - id: qwen-max
          enabled: false
    baidu:
      api_key: "${BAIDU_API_KEY}"
      models:
        - id: ernie-bot-4
          enabled: false

# 数据源配置
# 策略：低成本方案 + Level2 数据 + 简单舆情
data_sources:
  # 基础行情数据
  primary: tushare
  fallback: baostock

  # 实时行情
  realtime:
    - sina
    - qq

  # Level2 数据（爬取）
  level2:
    - eastmoney
    - sina

  # 舆情数据
  sentiment:
    - sina
    - cls
    - 21jingji
    - qq

  tushare:
    token: "${TUSHARE_TOKEN}"
    qps_limit: 5
    retry_times: 3
    # 预算：~200 元/年（基础积分）

  baostock:
    retry_times: 3
    # 免费，社区维护

  sina:
    enabled: true
    # 免费实时行情

  qq:
    enabled: true
    # 备用实时行情

  eastmoney:
    enabled: true
    # Level2 数据、资金流向
    crawl_delay: 1s  # 避免反爬

# Agent 配置
agents:
  technical:
    enabled: true
    model: claude-sonnet-4
    temperature: 0.3
    max_tokens: 2000
    tools: ["ma", "macd", "rsi", "pattern", "trend", "support_resistance"]

  fundamental:
    enabled: true
    model: claude-sonnet-4
    temperature: 0.2
    max_tokens: 2000
    tools: ["valuation", "growth", "profitability", "dupont"]

  capital:
    enabled: true
    model: claude-sonnet-4
    temperature: 0.3
    max_tokens: 2000
    tools: ["northbound", "mainforce", "large_order"]

  sentiment:
    enabled: true
    model: claude-sonnet-4
    temperature: 0.2
    max_tokens: 2000
    tools: ["news", "social", "bulletin"]

  chief:
    model: claude-opus-4
    temperature: 0.4
    max_tokens: 3000

# 权重配置
weights:
  default:
    technical: 0.25
    fundamental: 0.25
    capital: 0.25
    sentiment: 0.25
  # 按用户风险偏好调整
  by_risk_profile:
    conservative:
      fundamental: 0.35
      technical: 0.15
      capital: 0.25
      sentiment: 0.25
    aggressive:
      technical: 0.35
      fundamental: 0.15
      capital: 0.30
      sentiment: 0.20

# 风险管理
risk_management:
  max_position_single_stock: 0.30  # 单只股票最大仓位
  stop_loss_default: 0.08          # 默认止损比例
  max_drawdown_alert: 0.15         # 最大回撤预警
  blacklisted_stocks: []           # 黑名单股票

# 记忆配置
memory:
  vector_store: chromadb
  vector_store_path: ./data/vector_db
  embedding_model: bge-large-zh
  max_short_term_items: 20
  long_term_retention_days: 365

# 监控配置
monitoring:
  prometheus:
    enabled: true
    port: 9090
  metrics:
    enabled: true
    include:
      - request_count
      - response_time
      - agent_performance
      - error_rate
  alert:
    enabled: true
    webhook: "${ALERT_WEBHOOK}"
    thresholds:
      error_rate: 0.05
      response_time_p95: 10s

# API 配置
api:
  host: 0.0.0.0
  port: 8000
  cors_origins: ["*"]
  rate_limit:
    enabled: true
    requests_per_minute: 60
```

### 7.2 用户配置文件 (user_profile.yaml)
```yaml
user_123:
  # 风险画像
  risk_profile: balanced  # conservative/balanced/aggressive

  # 投资期限偏好
  investment_horizon: medium  # short/medium/long

  # 关注行业
  preferred_industries:
    - 消费
    - 医药
    - 科技

  # 关注列表
  watchlist:
    - 000001.SZ
    - 600036.SH
    - 000858.SZ

  # 持仓信息
  portfolio:
    000001.SZ:
      shares: 1000
      cost: 12.5
      entry_date: "2026-03-01"
    600036.SH:
      shares: 500
      cost: 38.2
      entry_date: "2026-02-15"

  # 通知偏好
  notification_preferences:
    price_alert: true
    volume_alert: true
    news_alert: true
    analysis_digest: daily  # none/daily/weekly

  # 显示偏好
  display_preferences:
    show_detailed_analysis: true
    show_confidence_level: true
    show_risk_warning: true
```

---

## 8. API 接口设计

### 8.1 RESTful API
```
# 股票分析
POST /api/v1/analyze/stock/{symbol}           # 分析单只股票
GET  /api/v1/analysis/{analysis_id}            # 获取分析结果

# 组合分析
POST /api/v1/analyze/portfolio                 # 分析投资组合
GET  /api/v1/portfolio/{portfolio_id}          # 获取组合详情
PUT  /api/v1/portfolio/{portfolio_id}          # 更新组合
DELETE /api/v1/portfolio/{portfolio_id}        # 删除组合

# 用户管理
GET  /api/v1/user/{user_id}/profile            # 获取用户画像
PUT  /api/v1/user/{user_id}/profile            # 更新用户画像
GET  /api/v1/user/{user_id}/watchlist          # 获取关注列表
POST /api/v1/user/{user_id}/watchlist/{symbol} # 添加关注
DELETE /api/v1/user/{user_id}/watchlist/{symbol} # 移除关注
GET  /api/v1/user/{user_id}/portfolio          # 获取持仓
POST /api/v1/user/{user_id}/portfolio          # 更新持仓

# 历史记录
GET  /api/v1/user/{user_id}/analysis-history   # 分析历史
GET  /api/v1/user/{user_id}/decisions          # 决策记录

# 反馈
POST /api/v1/feedback/analysis/{analysis_id}   # 提交分析反馈
POST /api/v1/feedback/outcome/{decision_id}    # 提交结果反馈

# 实时监控
WS   /api/v1/stream/{user_id}                  # WebSocket 实时推送
```

### 8.2 请求/响应示例

#### 8.2.1 单股分析
```json
// POST /api/v1/analyze/stock/000001.SZ
// Request
{
  "user_id": "user_123",
  "analysis_types": ["technical", "fundamental", "capital", "sentiment"],
  "timeframe": "daily"
}

// Response
{
  "analysis_id": "ana_20260329_001",
  "symbol": "000001.SZ",
  "timestamp": "2026-03-29T10:30:00Z",
  "status": "completed",
  "results": {
    "technical": {
      "score": 72,
      "trend": "upward",
      "indicators": {
        "ma": {"ma5": 11.8, "ma10": 11.5, "ma20": 11.2},
        "macd": {"dif": 0.15, "dea": 0.12, "histogram": 0.03},
        "rsi": 58
      },
      "support_levels": [11.5, 11.2],
      "resistance_levels": [12.0, 12.3],
      "recommendation": "买入",
      "stop_loss": 11.3,
      "confidence": 0.75
    },
    "fundamental": {
      "score": 65,
      "valuation": "合理",
      "pe": 5.2,
      "pb": 0.55,
      "roe": 10.5,
      "recommendation": "增持",
      "confidence": 0.70
    },
    "capital": {
      "score": 58,
      "flow_direction": "流入",
      "northbound_change": 1200000,
      "mainforce_net": 5800000,
      "recommendation": "观望",
      "confidence": 0.65
    },
    "sentiment": {
      "score": 45,
      "sentiment": "中性",
      "heat_index": 65,
      "news_sentiment": "中性",
      "recommendation": "观望",
      "confidence": 0.60
    }
  },
  "summary": {
    "composite_score": 60.0,
    "final_recommendation": "增持",
    "confidence": 0.70,
    "target_price": 12.5,
    "stop_loss": 11.3,
    "key_points": [
      "技术面呈现上涨趋势，突破关键阻力位",
      "基本面估值合理，ROE 稳定在 10% 以上",
      "资金面小幅流入，北向资金增持",
      "情绪面中性，等待催化剂"
    ],
    "risks": [
      "市场整体情绪偏弱",
      "银行板块政策不确定性"
    ]
  }
}
```

#### 8.2.2 WebSocket 实时推送
```json
// 连接到 WS /api/v1/stream/user_123

// 服务器推送 - 价格异动
{
  "type": "price_alert",
  "timestamp": "2026-03-29T10:35:00Z",
  "data": {
    "symbol": "000001.SZ",
    "event": "price_spike",
    "price": 11.95,
    "change_percent": 3.5,
    "message": "平安银行快速拉升 3.5%，突破日内高点"
  }
}

// 服务器推送 - 突发新闻
{
  "type": "news_alert",
  "timestamp": "2026-03-29T10:40:00Z",
  "data": {
    "symbol": "000001.SZ",
    "headline": "央行宣布降准 0.25 个百分点",
    "sentiment": "positive",
    "source": "新浪财经",
    "message": "对你关注的银行股构成利好"
  }
}
```

---

## 9. 技术栈建议

| 层次 | 技术选型 | 说明 |
|-----|---------|------|
| **后端框架** | FastAPI | 高性能异步 API，原生支持 WebSocket |
| **Agent 框架** | LangChain + 自研 | Agent 编排和工具调用 |
| **LLM** | Claude API (主) + 国产 (备) | 多模型支持，自动降级 |
| **向量数据库** | ChromaDB | 轻量级，易部署，支持持久化 |
| **关系数据库** | PostgreSQL | 用户数据、历史记录、配置存储 |
| **时序数据库** | InfluxDB / DolphinDB | 行情数据存储（可选，初期可用 PG） |
| **缓存** | Redis | 热点数据缓存、会话存储 |
| **消息队列** | Redis Streams | 事件总线 |
| **监控** | Prometheus + Grafana | 指标监控和告警 |
| **日志** | ELK Stack | 日志收集和分析 |

### 9.1 项目结构
```
trading/
├── config/
│   ├── config.yaml           # 主配置文件
│   ├── agents/               # Agent 配置
│   └── tools/                # 工具配置
├── src/
│   ├── environment/          # 环境层
│   │   ├── adapters/         # 数据源适配器
│   │   ├── market_rules.py   # 市场规则
│   │   └── event_bus.py      # 事件总线
│   ├── tools/                # 工具层
│   │   ├── technical/        # 技术分析工具
│   │   ├── fundamental/      # 基本面分析工具
│   │   ├── capital/          # 资金面工具
│   │   ├── sentiment/        # 情绪面工具
│   │   └── registry.py       # 工具注册表
│   ├── control/              # 控制层
│   │   ├── agents/           # Agent 实现
│   │   ├── workflows/        # 工作流编排
│   │   └── llm_router.py     # LLM 路由
│   ├── memory/               # 记忆层
│   │   ├── vector_store.py   # 向量存储
│   │   ├── user_profile.py   # 用户画像
│   │   └── history.py        # 历史记录
│   ├── evaluation/           # 评估层
│   │   ├── metrics.py        # 评估指标
│   │   ├── ab_test.py        # A/B 测试
│   │   └── feedback.py       # 反馈收集
│   └── api/                  # API 层
│       ├── routes/           # 路由定义
│       ├── websocket.py      # WebSocket 处理
│       └── middleware.py     # 中间件
├── tests/                    # 测试
├── scripts/                  # 脚本工具
├── data/                     # 本地数据（向量库等）
├── logs/                     # 日志文件
├── requirements.txt          # 依赖
├── Dockerfile               # 容器化
└── docker-compose.yml       # 容器编排
```

---

## 10. 里程碑规划

### Phase 1: 基础架构搭建 (2 周)
**目标**：完成环境层和工具层的基础功能

**任务**：
- [ ] 项目骨架搭建
- [ ] 配置文件结构设计
- [ ] Tushare 数据源适配
- [ ] 基础技术分析工具实现 (MA, MACD, RSI)
- [ ] 基础基本面工具实现
- [ ] 工具注册机制

**交付物**：
- 可运行的基础框架
- 能够获取行情数据并计算技术指标

### Phase 2: Agent 核心功能 (2 周)
**目标**：完成控制层 Agent 设计和工作流

**任务**：
- [ ] Agent 基类和 Prompt 模板
- [ ] 四个专业 Agent 实现
- [ ] 首席分析师 Agent 实现
- [ ] 并行调用机制
- [ ] 工作流编排

**交付物**：
- 完整的单股分析工作流
- 能够生成分析报告

### Phase 3: 记忆层实现 (1 周)
**目标**：完成记忆存储和检索功能

**任务**：
- [ ] 向量数据库集成
- [ ] Embedding 模型集成
- [ ] 相似案例检索
- [ ] 用户画像管理
- [ ] 历史记录存储

**交付物**：
- 相似股票检索功能
- 用户画像和个性化基础

### Phase 4: API 和前端原型 (2 周)
**目标**：完成 API 层和简单前端

**任务**：
- [ ] RESTful API 实现
- [ ] WebSocket 实时推送
- [ ] 用户认证
- [ ] 简单 Web 前端/小程序原型
- [ ] 基础交互流程

**交付物**：
- 可用的 API 服务
- 可交互的前端原型

### Phase 5: 评估和监控 (1 周)
**目标**：完成评估层和监控告警

**任务**：
- [ ] 评估指标计算
- [ ] A/B 测试框架
- [ ] Prometheus 监控
- [ ] 告警配置
- [ ] 日志系统

**交付物**：
- 完整的监控体系
- 效果评估报表

### Phase 6: 测试优化 (1 周)
**目标**：系统测试和优化

**任务**：
- [ ] 单元测试
- [ ] 集成测试
- [ ] 性能优化
- [ ] 文档编写
- [ ] 部署脚本

**交付物**：
- 生产就绪的系统
- 完整的文档

---

**总计：9 周**

---

## 11. 风险和挑战

| 风险 | 影响 | 缓解措施 |
|-----|------|---------|
| 数据源不稳定 | 高 | 多数据源备份，本地缓存 |
| LLM 输出不稳定 | 中 | Output Parser，重试机制 |
| 响应时间过长 | 中 | 并行调用，流式输出 |
| 建议准确率不达标 | 高 | 持续评估和优化，明确风险提示 |
| 合规风险 | 高 | 明确标注"仅供参考，不构成投资建议" |

---

## 12. 待确认事项

| 事项 | 当前决策 | 备注 |
|-----|---------|------|
| LLM 选择 | 多模型支持，Claude 为主，国产备选 | 通过配置切换 |
| 部署方式 | 混合部署 | 本地开发，云上生产 |
| 前端形态 | Web + 小程序 | 先做 Web 原型 |
| 数据源 | Tushare + 备用 | 初期够用，后期可扩展 |

---

## 附录 A: 示例分析报告

```
═══════════════════════════════════════════════════════════
                    股票分析报告
═══════════════════════════════════════════════════════════
股票：平安银行 (000001.SZ)
分析时间：2026-03-29 10:30:00
当前价格：11.85 元 (+2.15%)
═══════════════════════════════════════════════════════════

【综合评分】60.0 / 100
【投资建议】增持
【置信度】70%
【目标价位】12.50 元
【止损价位】11.30 元

───────────────────────────────────────────────────────────
各维度评分
───────────────────────────────────────────────────────────
技术面：72 分 ━━━━━━━━━━━━ 买入
基本面：65 分 ━━━━━━━━━━ 增持
资金面：58 分 ━━━━━━━━ 观望
情绪面：45 分 ━━━━━━ 观望

───────────────────────────────────────────────────────────
详细分析
───────────────────────────────────────────────────────────

【技术面分析】
趋势判断：上涨趋势
  - 股价站上所有均线，呈多头排列
  - MACD 金叉延续，红柱放大
  - RSI 58，处于强势区但未超买

关键位置：
  - 支撑位：11.50 元 (MA10)、11.20 元 (MA20)
  - 阻力位：12.00 元 (整数关口)、12.30 元 (前高)

操作建议：建议买入，突破 12 元可加仓，止损 11.30 元

───────────────────────────────────────────────────────────

【基本面分析】
估值判断：合理
  - PE(TTM): 5.2x，处于历史中低位
  - PB: 0.55x，低于行业平均
  - ROE: 10.5%，稳定性较好

公司质地：良好
  - 资产质量改善，不良率下降
  - 零售转型持续推进

长期价值：具备配置价值，但弹性有限

───────────────────────────────────────────────────────────

【资金面分析】
资金流向：小幅流入
  - 北向资金：净流入 120 万元
  - 主力资金：净流入 580 万元

聪明钱动向：北向资金连续 3 日增持

短期预期：预计维持震荡流入格局

───────────────────────────────────────────────────────────

【情绪面分析】
市场情绪：中性
  - 新闻舆情：中性偏正
  - 社交热度：中等
  - 无重大利好/利空催化剂

风险提示：关注即将发布的一季报

═══════════════════════════════════════════════════════════
风险提示
═══════════════════════════════════════════════════════════
1. 市场整体情绪偏弱，可能拖累个股表现
2. 银行板块政策不确定性，需关注监管动向
3. 本报告仅供参考，不构成投资建议，投资需谨慎
═══════════════════════════════════════════════════════════
```

---

## 附录 B: 数据源权威性和行业使用情况

### B.1 数据源分层概览

#### 第一梯队：机构级权威数据源（付费，3-10 万/年）

| 数据源 | 所属公司 | 年费 | 权威性 | 数据类型 | 适用场景 |
|--------|---------|------|--------|---------|---------|
| **Wind（万得）** | 上海万得 | 6-10 万 + | ★★★★★ | 全 | 专业机构、基金、券商研究所 |
| **Choice** | 东方财富 | 3-6 万 | ★★★★☆ | 全 | 中小企业、研究机构、大户 |
| **iFinD** | 同花顺 | 3-5 万 | ★★★★☆ | 全 | 中小企业、个人大户 |
| **Bloomberg** | 彭博 | 20 万 + | ★★★★★ | 全球 | 跨国机构、外资 |

**特点**：
- 数据最权威，有官方授权和合作
- 数据覆盖全面（行情、财务、公告、研报等）
- 有专业数据清洗和质量控制
- 价格昂贵，不适合个人项目

---

#### 第二梯队：量化平台数据源（免费~付费，0-5000 元/年）

| 数据源 | 所属公司 | 价格 | 权威性 | 数据类型 | 适用场景 |
|--------|---------|------|--------|---------|---------|
| **Tushare Pro** | 个人维护 | 免费~2000 元/年 | ★★★★☆ | A 股行情/财务/资金 | 量化研究、个人项目 |
| **聚宽 (JoinQuant)** | 聚宽网络 | 免费~付费 | ★★★★☆ | A 股全数据 | 量化策略回测 |
| **米筐 (RiceQuant)** | 米筐科技 | 免费~付费 | ★★★★☆ | A 股全数据 | 量化策略回测 |
| **优矿 (Uqer)** | 通联数据 | 免费~付费 | ★★★★☆ | A 股全数据 | 量化策略回测 |
| **Baostock** | 社区维护 | 免费 | ★★★☆☆ | A 股行情 | 个人学习、测试 |

**特点**：
- 数据来源可靠（多来自交易所或资讯商）
- 有规范 API 接口，易于集成
- 性价比高，适合个人和中小项目
- **Tushare Pro 是个人项目首选**

---

#### 第三梯队：免费网页数据源（爬虫获取）

| 数据源 | 类型 | 权威性 | 稳定性 | 反爬强度 | 说明 |
|--------|------|--------|--------|---------|------|
| **新浪财经 API** | 网页接口 | ★★★☆☆ | ★★★★☆ | 低 | 实时行情好，使用广泛 |
| **腾讯财经 API** | 网页接口 | ★★★☆☆ | ★★★☆☆ | 低 | 类似新浪，备用选择 |
| **财联社** | 财经媒体 | ★★★★☆ | ★★★★☆ | 中 | 电报快讯，7x24 小时 |
| **21 世纪经济报道** | 财经媒体 | ★★★★☆ | ★★★☆☆ | 中 | 深度财经新闻 |
| **东方财富网** | 网页接口 | ★★★☆☆ | ★★★☆☆ | 中 | 数据全，Level2 数据 |
| **Baostock** | 免费 API | ★★★☆☆ | ★★★☆☆ | 无 | 社区维护，证券宝 |
| **雪球 API** | 网页接口 | ★★☆☆☆ | ★★☆☆☆ | 中 | 情绪数据，非官方 |
| **股吧** | 网页接口 | ★★☆☆☆ | ★★☆☆☆ | 高 | 情绪数据，反爬严 |
| **巨潮资讯** | 官方指定 | ★★★★★ | ★★★★☆ | 中 | 证监会指定披露平台 |

**特点**：
- 免费或极低成本
- 稳定性一般，接口可能随时变动
- 需注意反爬策略和法律风险
- 适合开发和测试，生产环境需有备份

---

### B.2 本项目数据源选择（低成本方案）

```yaml
# 本项目的数据源配置策略
# 预算：~500 元/年（Tushare 积分 + 服务器成本）

data_strategy:
  # 核心数据 - 付费购买
  paid:
    - Tushare Pro (200 积分，约 200 元/年)
    # 覆盖：日 K/分钟 K/财务数据/资金流向（部分）

  # 实时数据 - 免费爬取
  free_realtime:
    - 新浪财经 API    # 实时行情
    - 腾讯财经 API    # 备用行情

  # Level2 数据 - 爬取
  level2:
    - 东方财富网      # 盘口数据、大单流向
    - 新浪财经        # 有限的 Level2

  # 舆情数据 - 爬取
  sentiment:
    - 新浪财经新闻    # 新闻标题 + 内容
    - 财联社         # 电报快讯、7x24 小时
    - 21 世纪经济报道   # 深度财经新闻
    - 腾讯财经新闻    # 备用
    - 雪球            # 情绪数据（控制频率）

  # 公告数据 - 官方
  announcement:
    - 巨潮资讯        # 证监会指定，最权威
    - 上交所/深交所    # 官方数据
```

---

### B.3 数据源对比矩阵

#### 基础行情数据源对比
| 需求 | Tushare | Baostock | 新浪财经 | 东方财富 | Wind |
|-----|---------|----------|---------|---------|------|
| 日 K 数据 | ✓ | ✓ | ✓ | ✓ | ✓ |
| 分钟 K | ✓ | ✓ | ✓ | ✗ | ✓ |
| 实时行情 | ✗ | ✗ | ✓ | ✓ | ✓ |
| 财务数据 | ✓ | ✓ | ✗ | ✗ | ✓ |
| 资金流向 | △ | ✗ | ✗ | ✓ | ✓ |
| Level2 | ✗ | ✗ | △ | ✓ | ✓ |
| API 规范 | ✓ | ✓ | ✗ | ✗ | ✓ |
| 稳定性 | ★★★★ | ★★★ | ★★★★ | ★★★ | ★★★★★ |
| 成本 | 低 | 免费 | 免费 | 免费 | 极高 |

#### 舆情数据源对比
| 需求 | 财联社 | 21 世纪经济 | 新浪财经 | 腾讯财经 | Wind |
|-----|--------|-----------|---------|---------|------|
| 电报快讯 | ✓ | ✗ | △ | ✗ | ✓ |
| 深度报道 | ✗ | ✓ | △ | △ | ✓ |
| 更新速度 | ★★★★★ | ★★★☆☆ | ★★★★☆ | ★★★★☆ | ★★★★★ |
| 新闻覆盖面 | ★★★★☆ | ★★★☆☆ | ★★★★☆ | ★★★★☆ | ★★★★★ |
| 爬取难度 | 中 | 中 | 低 | 低 | N/A |
| 权威性 | ★★★★☆ | ★★★★☆ | ★★★☆☆ | ★★★☆☆ | ★★★★★ |

说明：
- ✓ = 支持良好
- △ = 支持有限
- ✗ = 不支持或不推荐

---

### B.4 爬虫注意事项

```yaml
# 爬取免费数据源时的注意事项
crawler_guidelines:
  # 通用规则
  general:
    - 设置合理请求间隔（>= 1s）
    - 添加 User-Agent 轮换
    - 使用代理 IP 池（如有需要）
    - 遵守 robots.txt（建议）

  # 雪球
  xueqiu:
    - 需要登录态（Cookie）
    - 有访问频率限制
    - 建议只抓取公开数据

  # 股吧
  guba:
    - 反爬较严
    - 需要验证码处理
    - 建议降低爬取频率

  # 东方财富
  eastmoney:
    - Level2 数据有延迟（15 分钟）
    - 大单数据可爬取
    - 注意接口加密参数

  # 财联社
  cls:
    - 电报快讯更新快
    - 有反爬措施
    - 建议控制爬取频率

  # 21 世纪经济报道
  sichuang:
    - 深度财经新闻质量高
    - 文章较长，需解析正文
    - 注意版权，仅抓取标题和摘要

  # 法律风险
  legal:
    - 仅抓取公开数据
    - 不用于商业用途
    - 不大量下载（控制频率）
    - 不提供原始数据下载
```

---

### B.5 未来升级路径

```
阶段 1（当前）：低成本方案
├── Tushare Pro (200 元/年)
├── 免费数据源（爬取）
└── 预算：~500 元/年

      ↓ 升级条件：用户增长/数据需求提升

阶段 2：中等预算方案
├── Tushare Pro (高积分，2000 元/年)
├── 付费 Level2 数据（可选，3000 元/年）
└── 预算：~5000 元/年

      ↓ 升级条件：商业化/机构客户

阶段 3：机构级方案
├── Choice/iFinD (3-5 万/年)
├── 付费舆情数据服务
└── 预算：~5-10 万/年
```
