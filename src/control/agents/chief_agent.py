"""
Chief Agent - 首席分析师 Agent（协调器）
"""

from typing import Dict, Any, List

from .base import BaseAgent


class ChiefAgent(BaseAgent):
    """首席分析师 Agent - 负责综合各维度分析形成投资建议"""

    def __init__(self, config: Dict = None):
        super().__init__("chief", config or {"model": "claude-opus-4", "temperature": 0.4})

    def get_system_prompt(self) -> str:
        return """你是首席股票分析师，负责综合各维度分析形成投资建议。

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
6. 风险提示（至少 2 条）"""

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """综合各维度分析形成投资建议"""
        # 汇总各 Agent 的分析结果
        agent_results = context.get("agent_results", {})

        messages = [
            {
                "role": "user",
                "content": self._build_analysis_prompt(agent_results, context),
            }
        ]

        response = self.call_llm(messages)
        return self.parse_response(response, agent_results)

    def _build_analysis_prompt(self, agent_results: Dict, context: Dict) -> str:
        """构建分析 Prompt"""
        weights = context.get("weights", {"technical": 0.25, "fundamental": 0.25, "capital": 0.25, "sentiment": 0.25})

        tech = agent_results.get("technical", {})
        fund = agent_results.get("fundamental", {})
        cap = agent_results.get("capital", {})
        sent = agent_results.get("sentiment", {})

        prompt = f"""各维度分析结果：

技术面：评分={tech.get('score', 'N/A')}, 建议={tech.get('recommendation', 'N/A')}
基本面：评分={fund.get('score', 'N/A')}, 建议={fund.get('recommendation', 'N/A')}
资金面：评分={cap.get('score', 'N/A')}, 建议={cap.get('recommendation', 'N/A')}
情绪面：评分={sent.get('score', 'N/A')}, 建议={sent.get('recommendation', 'N/A')}

权重配置：技术={weights.get('technical', 0.25)}, 基本={weights.get('fundamental', 0.25)}, 资金={weights.get('capital', 0.25)}, 情绪={weights.get('sentiment', 0.25)}

请综合各维度分析，形成最终投资建议。"""
        return prompt

    def parse_response(self, response: str, agent_results: Dict) -> Dict[str, Any]:
        """解析首席分析师结果"""
        # 计算综合评分
        scores = [
            agent_results.get("technical", {}).get("score", 50),
            agent_results.get("fundamental", {}).get("score", 50),
            agent_results.get("capital", {}).get("score", 50),
            agent_results.get("sentiment", {}).get("score", 50),
        ]
        composite_score = sum(scores) / len(scores) if scores else 50

        return {
            "composite_score": composite_score,
            "final_recommendation": self._get_recommendation(composite_score),
            "agent_results": agent_results,
            "raw_response": response,
        }

    def _get_recommendation(self, score: float) -> str:
        """根据评分获取投资建议"""
        if score >= 75:
            return "买入"
        elif score >= 60:
            return "增持"
        elif score >= 40:
            return "观望"
        elif score >= 25:
            return "减持"
        else:
            return "卖出"
