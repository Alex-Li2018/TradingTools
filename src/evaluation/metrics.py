"""
Metrics Collector - 指标收集器
"""

from typing import Dict, Any, Optional
from datetime import datetime
from collections import defaultdict
import json


class MetricsCollector:
    """指标收集器"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.metrics: Dict[str, Any] = defaultdict(list)
        self.counters: Dict[str, int] = defaultdict(int)
        self.gauges: Dict[str, float] = {}

    def increment(self, name: str, value: int = 1) -> None:
        """增加计数器"""
        self.counters[name] += value

    def set_gauge(self, name: str, value: float) -> None:
        """设置仪表值"""
        self.gauges[name] = value

    def record(self, name: str, value: Any, timestamp: datetime = None) -> None:
        """记录指标值"""
        if timestamp is None:
            timestamp = datetime.now()

        self.metrics[name].append({"timestamp": timestamp.isoformat(), "value": value})

    def get_counter(self, name: str) -> int:
        """获取计数器值"""
        return self.counters.get(name, 0)

    def get_gauge(self, name: str) -> Optional[float]:
        """获取仪表值"""
        return self.gauges.get(name)

    def get_history(self, name: str, limit: int = 100) -> list:
        """获取历史数据"""
        data = self.metrics.get(name, [])
        return data[-limit:]

    def get_all_metrics(self) -> Dict[str, Any]:
        """获取所有指标"""
        return {
            "counters": dict(self.counters),
            "gauges": self.gauges,
            "metrics": {k: v[-100:] for k, v in self.metrics.items()},
        }

    def export_prometheus(self) -> str:
        """导出 Prometheus 格式"""
        lines = []

        # Counters
        for name, value in self.counters.items():
            lines.append(f"# TYPE {name} counter")
            lines.append(f"{name} {value}")

        # Gauges
        for name, value in self.gauges.items():
            lines.append(f"# TYPE {name} gauge")
            lines.append(f"{name} {value}")

        return "\n".join(lines)

    # 便捷方法
    def record_request(self, endpoint: str, duration: float, success: bool) -> None:
        """记录请求"""
        self.increment("request_total")
        self.increment(f"request_{endpoint}_total")
        if success:
            self.increment("request_success_total")
        else:
            self.increment("request_error_total")
        self.record("request_duration", duration)

    def record_agent_analysis(self, agent: str, score: float, duration: float) -> None:
        """记录 Agent 分析"""
        self.increment(f"agent_{agent}_analysis_total")
        self.record(f"agent_{agent}_score", score)
        self.record(f"agent_{agent}_duration", duration)
