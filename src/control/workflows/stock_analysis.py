"""
Stock Analysis Workflow - 单股分析工作流
"""

from typing import Dict, Any, List
from datetime import datetime

from ..agents import (
    TechnicalAgent,
    FundamentalAgent,
    CapitalAgent,
    SentimentAgent,
    ChiefAgent,
)


class StockAnalysisWorkflow:
    """单股分析工作流"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.weights = self.config.get("weights", {"technical": 0.25, "fundamental": 0.25, "capital": 0.25, "sentiment": 0.25})

        # 初始化各 Agent
        self.technical_agent = TechnicalAgent(config.get("agents", {}).get("technical"))
        self.fundamental_agent = FundamentalAgent(config.get("agents", {}).get("fundamental"))
        self.capital_agent = CapitalAgent(config.get("agents", {}).get("capital"))
        self.sentiment_agent = SentimentAgent(config.get("agents", {}).get("sentiment"))
        self.chief_agent = ChiefAgent(config.get("agents", {}).get("chief"))

        self._initialized = False

    def initialize(self) -> bool:
        """初始化工作流"""
        agents = [
            self.technical_agent,
            self.fundamental_agent,
            self.capital_agent,
            self.sentiment_agent,
            self.chief_agent,
        ]

        for agent in agents:
            if not agent.initialize():
                return False

        self._initialized = True
        return True

    def execute(self, symbol: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行单股分析工作流

        Args:
            symbol: 股票代码
            data: 分析所需数据

        Returns:
            分析结果
        """
        if not self._initialized:
            self.initialize()

        # 并行执行四个 Agent 分析
        agent_results = {}

        # 技术面分析
        tech_context = {"data": data.get("market_data", {}), "indicators": data.get("technical_indicators", {})}
        agent_results["technical"] = self.technical_agent.analyze(tech_context)

        # 基本面分析
        fund_context = {"financials": data.get("financials", {})}
        agent_results["fundamental"] = self.fundamental_agent.analyze(fund_context)

        # 资金面分析
        cap_context = {"capital_flow": data.get("capital_flow", {})}
        agent_results["capital"] = self.capital_agent.analyze(cap_context)

        # 情绪面分析
        sent_context = {"sentiment": data.get("sentiment", {})}
        agent_results["sentiment"] = self.sentiment_agent.analyze(sent_context)

        # 首席分析师汇总
        chief_context = {"agent_results": agent_results, "weights": self.weights}
        final_result = self.chief_agent.analyze(chief_context)

        # 整合结果
        return {
            "symbol": symbol,
            "timestamp": datetime.now().isoformat(),
            "agent_results": agent_results,
            "final_result": final_result,
        }

    def get_status(self) -> Dict[str, bool]:
        """获取各 Agent 状态"""
        return {
            "technical": self.technical_agent.is_ready(),
            "fundamental": self.fundamental_agent.is_ready(),
            "capital": self.capital_agent.is_ready(),
            "sentiment": self.sentiment_agent.is_ready(),
            "chief": self.chief_agent.is_ready(),
        }
