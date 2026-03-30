"""
CLS Adapter - 财联社数据源适配器
提供电报快讯数据，7x24 小时实时财经新闻
"""

import requests
import re
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import pandas as pd

from .base import BaseAdapter


class CLSAdapter(BaseAdapter):
    """财联社数据源适配器"""

    def __init__(self, config: Optional[Dict] = None):
        super().__init__("cls", config or {})
        self.base_url = "https://www.cls.cn"
        self.last_request_time = 0
        self.min_interval = 3.0  # 最小请求间隔 3 秒，避免反爬

    def connect(self) -> bool:
        """连接到财联社"""
        try:
            headers = self._get_headers()
            response = requests.get(self.base_url, headers=headers, timeout=10)
            if response.status_code == 200:
                self._initialized = True
                return True
            return False
        except Exception as e:
            print(f"财联社连接失败：{e}")
            return False

    def disconnect(self) -> None:
        """断开连接"""
        self._initialized = False

    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://www.cls.cn/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        }

    def _rate_limit(self) -> None:
        """限流控制"""
        import time
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()

    def _parse_telegraph_from_html(self, html: str) -> List[Dict]:
        """从 HTML 中解析电报数据"""
        try:
            # 查找 __NEXT_DATA__ 中的 JSON 数据
            match = re.search(r'id="__NEXT_DATA__"[^>]*>(\{.*?\})</script>', html)
            if not match:
                return []

            data = json.loads(match.group(1))
            telegraph_list = data.get("props", {}).get("initialState", {}).get("telegraph", {}).get("telegraphList", [])

            result = []
            for item in telegraph_list:
                ctime = item.get("ctime", 0)
                pub_datetime = datetime.fromtimestamp(ctime) if ctime > 0 else datetime.now()

                result.append({
                    "source": "财联社",
                    "title": item.get("title", ""),
                    "content": item.get("content", "") or item.get("brief", ""),
                    "url": item.get("shareurl", f"https://www.cls.cn/detail/{item.get('id', '')}"),
                    "publish_time": pub_datetime,
                    "category": "电报快讯",
                    "id": item.get("id", ""),
                })

            return result
        except Exception as e:
            print(f"解析财联社数据失败：{e}")
            return []

    def get_kline(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """财联社不提供 K 线数据"""
        return pd.DataFrame()

    def get_financials(self, symbol: str, report_type: str) -> Dict[str, Any]:
        """财联社不提供财务数据"""
        return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """财联社不提供资金流向数据"""
        return {}

    def get_news(self, symbol: str = None, start: datetime = None, end: datetime = None) -> List[Dict]:
        """
        获取电报快讯数据

        Args:
            symbol: 股票代码（可选，用于过滤相关新闻）
            start: 开始时间
            end: 结束时间

        Returns:
            新闻列表
        """
        if not self._initialized:
            raise RuntimeError("财联社未连接")

        if end is None:
            end = datetime.now()
        if start is None:
            start = end - timedelta(days=7)

        try:
            self._rate_limit()

            url = f"{self.base_url}/telegraph"
            headers = self._get_headers()
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()

            news_list = self._parse_telegraph_from_html(response.text)

            # 时间范围过滤
            filtered_list = []
            for item in news_list:
                if item["publish_time"] < start or item["publish_time"] > end:
                    continue

                # 关键词过滤（如果有 symbol）
                if symbol:
                    content = item.get("content", "") + item.get("title", "")
                    if symbol[:6] not in content:
                        continue

                filtered_list.append(item)

            return filtered_list

        except Exception as e:
            print(f"获取财联社新闻失败：{e}")
            return []

    def get_telegraph(self, limit: int = 50) -> List[Dict]:
        """
        获取最新电报快讯

        Args:
            limit: 返回数量限制

        Returns:
            电报列表
        """
        if not self._initialized:
            raise RuntimeError("财联社未连接")

        try:
            self._rate_limit()

            url = f"{self.base_url}/telegraph"
            headers = self._get_headers()
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()

            news_list = self._parse_telegraph_from_html(response.text)

            return news_list[:limit]

        except Exception as e:
            print(f"获取电报快讯失败：{e}")
            return []

    def get_realtime_quote(self, symbol: str) -> Dict[str, Any]:
        """财联社不提供实时行情"""
        return {}
