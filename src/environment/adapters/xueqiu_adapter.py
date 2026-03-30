"""
XueQiu Adapter - 雪球数据源适配器
提供社交媒体情绪数据、用户讨论热度
"""

import requests
import time
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import pandas as pd
import re

from .base import BaseAdapter


class XueQiuAdapter(BaseAdapter):
    """雪球数据源适配器"""

    def __init__(self, config: Optional[Dict] = None):
        super().__init__("xueqiu", config or {})
        self.base_url = "https://xueqiu.com"
        self.last_request_time = 0
        self.min_interval = 2.0
        self.cookie = (config or {}).get("cookie", "")

    def connect(self) -> bool:
        """连接到雪球"""
        try:
            # 测试连接
            headers = self._get_headers()
            response = requests.get(self.base_url, headers=headers, timeout=10)
            if response.status_code == 200:
                self._initialized = True
                return True
            return False
        except Exception as e:
            print(f"雪球连接失败：{e}")
            return False

    def disconnect(self) -> None:
        """断开连接"""
        self._initialized = False

    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        headers = {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://xueqiu.com/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "X-Requested-With": "XMLHttpRequest",
        }
        if self.cookie:
            headers["Cookie"] = self.cookie
        return headers

    def _rate_limit(self) -> None:
        """限流控制"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()

    def get_kline(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """雪球不提供 K 线数据 API"""
        return pd.DataFrame()

    def get_financials(self, symbol: str, report_type: str) -> Dict[str, Any]:
        """雪球不提供财务数据 API"""
        return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """雪球不提供资金流向数据"""
        return {}

    def get_realtime_quote(self, symbol: str) -> Dict[str, Any]:
        """雪球不提供实时行情 API"""
        return {}

    def get_stock_discuss(
        self,
        symbol: str,
        limit: int = 20
    ) -> List[Dict]:
        """
        获取个股讨论帖子

        Args:
            symbol: 股票代码
            limit: 返回数量限制

        Returns:
            讨论帖子列表
        """
        if not self._initialized:
            raise RuntimeError("雪球未连接")

        discuss_list = []

        try:
            self._rate_limit()

            # 雪球股票代码格式转换
            xueqiu_symbol = self._convert_symbol(symbol)

            url = f"{self.base_url}/stock/posts.json"
            params = {
                "symbol_id": xueqiu_symbol,
                "count": limit,
                "sort": "time",
            }

            headers = self._get_headers()
            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()

            data = response.json()

            if not data:
                return []

            for post in data:
                create_time = post.get("created_at", 0)
                pub_datetime = datetime.fromtimestamp(create_time / 1000) if create_time else datetime.now()

                discuss_list.append({
                    "source": "雪球",
                    "title": post.get("title", ""),
                    "content": post.get("text", ""),
                    "url": f"{self.base_url}{post.get('target', '')}",
                    "publish_time": pub_datetime,
                    "user": post.get("user", {}).get("screen_name", ""),
                    "likes": post.get("fav_count", 0),
                    "comments": post.get("reply_count", 0),
                    "retweets": post.get("retweet_count", 0),
                })

        except Exception as e:
            print(f"获取讨论数据失败：{e}")

        return discuss_list

    def get_hot_posts(self, limit: int = 20) -> List[Dict]:
        """
        获取热门帖子

        Args:
            limit: 返回数量限制

        Returns:
            热门帖子列表
        """
        if not self._initialized:
            raise RuntimeError("雪球未连接")

        hot_posts = []

        try:
            self._rate_limit()

            url = f"{self.base_url}/hot-lists/v1/stocks"
            params = {
                "page": "1",
                "size": limit,
            }

            headers = self._get_headers()
            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()

            data = response.json()

            if not data or "data" not in data:
                return []

            for item in data["data"]:
                hot_posts.append({
                    "symbol": item.get("symbol", ""),
                    "name": item.get("name", ""),
                    "current": item.get("current", 0),
                    "change_percent": item.get("percent", 0),
                    "hot_value": item.get("hot_value", 0),
                })

        except Exception as e:
            print(f"获取热门帖子失败：{e}")

        return hot_posts

    def get_sentiment_index(self, symbol: str, days: int = 7) -> Dict[str, Any]:
        """
        获取情绪指数

        Args:
            symbol: 股票代码
            days: 天数

        Returns:
            情绪指数数据
        """
        if not self._initialized:
            raise RuntimeError("雪球未连接")

        try:
            # 获取讨论数据
            discuss_list = self.get_stock_discuss(symbol, limit=50)

            if not discuss_list:
                return {}

            # 简单情绪分析
            positive_count = 0
            negative_count = 0
            neutral_count = 0

            positive_keywords = ["涨", "利好", "买入", "看好", "机会", "突破", "强势"]
            negative_keywords = ["跌", "利空", "卖出", "看空", "风险", "跌破", "弱势"]

            for post in discuss_list:
                content = post.get("content", "") + post.get("title", "")
                has_positive = any(kw in content for kw in positive_keywords)
                has_negative = any(kw in content for kw in negative_keywords)

                if has_positive and not has_negative:
                    positive_count += 1
                elif has_negative and not has_positive:
                    negative_count += 1
                else:
                    neutral_count += 1

            total = positive_count + negative_count + neutral_count
            if total == 0:
                return {}

            return {
                "symbol": symbol,
                "days": days,
                "positive_ratio": positive_count / total,
                "negative_ratio": negative_count / total,
                "neutral_ratio": neutral_count / total,
                "sentiment_score": (positive_count - negative_count) / total * 100,
                "total_posts": len(discuss_list),
                "hot_level": "高" if len(discuss_list) > 30 else "中" if len(discuss_list) > 10 else "低",
            }

        except Exception as e:
            print(f"获取情绪指数失败：{e}")
            return {}

    def get_news(self, symbol: str, start: datetime = None, end: datetime = None) -> List[Dict]:
        """
        获取雪球新闻/帖子数据

        Args:
            symbol: 股票代码
            start: 开始时间
            end: 结束时间

        Returns:
            新闻/帖子列表
        """
        if not self._initialized:
            raise RuntimeError("雪球未连接")

        if end is None:
            end = datetime.now()
        if start is None:
            start = end - timedelta(days=7)

        news_list = []

        try:
            discuss_list = self.get_stock_discuss(symbol, limit=50)

            for post in discuss_list:
                pub_time = post["publish_time"]
                if pub_time < start or pub_time > end:
                    continue

                news_list.append({
                    "source": "雪球",
                    "title": post.get("title", "") or post.get("content", "")[:50],
                    "content": post.get("content", ""),
                    "url": post.get("url", ""),
                    "publish_time": pub_time,
                    "category": "社交媒体",
                    "sentiment": "positive" if post.get("likes", 0) > 10 else "neutral",
                })

        except Exception as e:
            print(f"获取雪球新闻失败：{e}")

        return news_list

    def _convert_symbol(self, symbol: str) -> str:
        """
        转换股票代码为雪球格式
        雪球格式：SH/SZ + 6 位代码
        """
        if symbol.endswith(".SH"):
            return "SH" + symbol.replace(".SH", "")
        elif symbol.endswith(".SZ"):
            return "SZ" + symbol.replace(".SZ", "")
        return symbol
