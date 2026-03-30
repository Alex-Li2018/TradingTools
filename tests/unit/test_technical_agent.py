"""
测试技术面分析 Agent
"""

import pytest
from src.control.agents.technical_agent import TechnicalAgent


class TestTechnicalAgent:
    """技术面分析 Agent 测试"""

    def test_agent_initialization(self):
        """测试 Agent 初始化"""
        config = {"model": "claude-sonnet-4", "temperature": 0.3}
        agent = TechnicalAgent(config)

        assert agent.name == "technical"
        assert agent.model == "claude-sonnet-4"
        assert agent.temperature == 0.3

    def test_get_system_prompt(self):
        """测试 System Prompt"""
        agent = TechnicalAgent()
        prompt = agent.get_system_prompt()

        assert "技术分析师" in prompt
        assert "趋势判断" in prompt
        assert "支撑位" in prompt
        assert "阻力位" in prompt

    def test_parse_response(self):
        """测试响应解析"""
        agent = TechnicalAgent()
        response = "这是一个测试响应"

        result = agent.parse_response(response)
        assert result["raw_response"] == response
        assert result["agent"] == "technical"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
