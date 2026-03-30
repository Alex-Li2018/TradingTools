"""
Century21 Adapter - 21 世纪经济报道数据源适配器
提供深度财经新闻数据
"""

import requests
import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import pandas as pd

from .base import BaseAdapter


class Century21Adapter(BaseAdapter):
    """21 世纪经济报道数据源适配器"""

    def __init__(self, config: Optional[Dict] = None):
        super().__init__("21century", config or {})
        self.base_url = "https://www.21jingji.com"
        self.last_request_time = 0
        self.min_interval = 3.0  # 最小请求间隔 3 秒，避免反爬

    def connect(self) -> bool:
        """连接到 21 世纪经济报道"""
        try:
            headers = self._get_headers()
            response = requests.get(self.base_url, headers=headers, timeout=20)
            if response.status_code == 200:
                self._initialized = True
                return True
            return False
        except Exception as e:
            print(f"21 世纪经济报道连接失败：{e}")
            return False

    def disconnect(self) -> None:
        """断开连接"""
        self._initialized = False

    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://www.21jingji.com/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        }

    def _rate_limit(self) -> None:
        """限流控制"""
        import time
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()

    def _parse_articles_from_html(self, html: str, base_url: str) -> List[Dict]:
        """从 HTML 中解析文章列表"""
        articles = []

        # 匹配文章链接
        pattern = r'href="(https://www\.21jingji\.com/article/[^"]+)"'
        matches = re.findall(pattern, html)

        # 去重
        seen_urls = set()
        for url in matches:
            if url in seen_urls:
                continue
            seen_urls.add(url)

            # 从 URL 提取时间
            # 格式：https://www.21jingji.com/article/20260330/herald/xxx.html
            date_match = re.search(r'/article/(\d{8})/', url)
            if date_match:
                date_str = date_match.group(1)
                try:
                    pub_datetime = datetime.strptime(date_str, "%Y%m%d")
                except:
                    pub_datetime = datetime.now()
            else:
                pub_datetime = datetime.now()

            articles.append({
                "source": "21 世纪经济报道",
                "title": "",  # 需要进一步获取
                "content": "",
                "url": url,
                "publish_time": pub_datetime,
                "category": "深度报道",
            })

        return articles

    def get_kline(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """21 世纪经济报道不提供 K 线数据"""
        return pd.DataFrame()

    def get_financials(self, symbol: str, report_type: str) -> Dict[str, Any]:
        """21 世纪经济报道不提供财务数据"""
        return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """21 世纪经济报道不提供资金流向数据"""
        return {}

    def get_realtime_quote(self, symbol: str) -> Dict[str, Any]:
        """21 世纪经济报道不提供实时行情"""
        return {}

    def get_news(self, symbol: str = None, start: datetime = None, end: datetime = None) -> List[Dict]:
        """
        获取深度财经新闻

        Args:
            symbol: 股票代码（可选，用于过滤相关新闻）
            start: 开始时间
            end: 结束时间

        Returns:
            新闻列表
        """
        if not self._initialized:
            raise RuntimeError("21 世纪经济报道未连接")

        if end is None:
            end = datetime.now()
        if start is None:
            start = end - timedelta(days=7)

        news_list = []

        try:
            self._rate_limit()

            # 获取首页
            url = self.base_url
            headers = self._get_headers()
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()

            articles = self._parse_articles_from_html(response.text, url)

            for article in articles:
                # 时间范围过滤
                if article["publish_time"] < start or article["publish_time"] > end:
                    continue

                # 关键词过滤（如果有 symbol）
                if symbol:
                    # 需要获取文章全文才能判断
                    # 为节省请求，先跳过
                    continue

                news_list.append(article)

        except Exception as e:
            print(f"获取 21 世纪经济报道新闻失败：{e}")

        return news_list

    def get_latest_news(self, limit: int = 20) -> List[Dict]:
        """
        获取最新新闻

        Args:
            limit: 返回数量限制

        Returns:
            新闻列表
        """
        if not self._initialized:
            raise RuntimeError("21 世纪经济报道未连接")

        news_list = []

        try:
            self._rate_limit()

            # 获取首页
            url = self.base_url
            headers = self._get_headers()
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()

            articles = self._parse_articles_from_html(response.text, url)

            # 获取文章标题（可选，需要额外请求）
            # 为节省请求，只返回前 limit 条
            news_list = articles[:limit]

        except Exception as e:
            print(f"获取最新新闻失败：{e}")

        return news_list

    def get_channel_news(self, channel: str = "capital", limit: int = 20) -> List[Dict]:
        """
        获取频道新闻

        Args:
            channel: 频道名称 (capital/finance/business/technology 等)
            limit: 返回数量限制

        Returns:
            新闻列表
        """
        if not self._initialized:
            raise RuntimeError("21 世纪经济报道未连接")

        news_list = []

        try:
            self._rate_limit()

            url = f"{self.base_url}/channel/{channel}"
            headers = self._get_headers()
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()

            articles = self._parse_articles_from_html(response.text, url)
            news_list = articles[:limit]

        except Exception as e:
            print(f"获取频道新闻失败：{e}")

        return news_list
