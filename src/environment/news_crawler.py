"""
News Crawler - 新闻资讯爬虫
从多个来源爬取财经新闻
"""

import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
import time
import re


class NewsCrawler:
    """新闻资讯爬虫基类"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.delay = self.config.get("crawl_delay", 1.0)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        }
        self._last_request = 0

    def _rate_limit(self) -> None:
        """限流"""
        elapsed = time.time() - self._last_request
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self._last_request = time.time()

    def fetch(self, url: str) -> Optional[str]:
        """获取网页内容"""
        self._rate_limit()
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.text
        except Exception as e:
            print(f"爬取失败 {url}: {e}")
            return None

    def parse(self, html: str) -> List[Dict]:
        """解析网页内容"""
        raise NotImplementedError

    def get_news(self, symbol: str = None, limit: int = 20) -> List[Dict]:
        """获取新闻"""
        raise NotImplementedError


class SinaNewsCrawler(NewsCrawler):
    """新浪财经新闻爬虫"""

    def __init__(self, config: Dict = None):
        super().__init__(config or {})
        self.base_url = "https://finance.sina.com.cn"

    def get_news(self, symbol: str = None, limit: int = 20) -> List[Dict]:
        """
        获取新浪财经新闻

        Args:
            symbol: 股票代码（可选）
            limit: 数量限制

        Returns:
            新闻列表
        """
        news_list = []

        # 获取首页新闻
        try:
            html = self.fetch(self.base_url + "/stock/")
            if html:
                news_list.extend(self._parse_index(html))
        except Exception as e:
            print(f"获取新浪首页新闻失败：{e}")

        # 如果有股票代码，获取相关个股新闻
        if symbol:
            try:
                # 新浪财经个股新闻 URL
                symbol_code = symbol.replace(".SH", "").replace(".SZ", "")
                url = f"https://finance.sina.com.cn/realstock/company_{symbol_code}/news.shtml"
                html = self.fetch(url)
                if html:
                    news_list.extend(self._parse_stock_news(html, symbol))
            except Exception as e:
                print(f"获取新浪个股新闻失败：{e}")

        return news_list[:limit]

    def _parse_index(self, html: str) -> List[Dict]:
        """解析首页新闻"""
        news_list = []
        soup = BeautifulSoup(html, "html.parser")

        # 查找新闻链接（简化版，实际需要根据页面结构调整）
        for link in soup.find_all("a", href=True):
            href = link.get("href", "")
            title = link.get_text(strip=True)

            if title and len(title) > 5 and href.startswith("http"):
                news_list.append(
                    {
                        "title": title,
                        "url": href,
                        "source": "新浪财经",
                        "timestamp": datetime.now().isoformat(),
                        "sentiment": "neutral",  # 需要后续情感分析
                    }
                )

        return news_list

    def _parse_stock_news(self, html: str, symbol: str) -> List[Dict]:
        """解析个股新闻"""
        news_list = []
        soup = BeautifulSoup(html, "html.parser")

        for item in soup.find_all("li"):
            link = item.find("a")
            if link:
                title = link.get_text(strip=True)
                href = link.get("href", "")
                time_elem = item.find("span", class_="date")

                news_list.append(
                    {
                        "title": title,
                        "url": href,
                        "source": "新浪财经",
                        "symbol": symbol,
                        "timestamp": datetime.now().isoformat(),
                        "sentiment": "neutral",
                    }
                )

        return news_list


class CLSCrawler(NewsCrawler):
    """财联社电报爬虫"""

    def __init__(self, config: Dict = None):
        super().__init__(config or {})
        self.base_url = "https://www.cls.cn"
        self.api_url = "https://www.cls.cn/nodeapi/updateNewsList"

    def get_news(self, symbol: str = None, limit: int = 20) -> List[Dict]:
        """
        获取财联社电报

        Args:
            symbol: 股票代码（可选）
            limit: 数量限制

        Returns:
            新闻列表
        """
        news_list = []

        try:
            # 财联社电报 API 参数
            params = {
                "categoryCode": "ywsy",  # 要闻
                "lastTime": str(int(time.time() * 1000)),
                "os": "web",
            }

            headers = self.headers.copy()
            headers["Referer"] = self.base_url + "/telegraph"

            response = requests.get(
                self.api_url,
                params=params,
                headers=headers,
                timeout=10,
            )
            response.raise_for_status()

            data = response.json()
            if data.get("code") == 200 and data.get("data"):
                for item in data["data"]:
                    news_list.append(
                        {
                            "title": item.get("title", ""),
                            "content": item.get("content", ""),
                            "url": self.base_url + "/detail/" + str(item.get("id", "")),
                            "source": "财联社",
                            "timestamp": datetime.fromtimestamp(item.get("ctime", 0)).isoformat(),
                            "sentiment": self._detect_sentiment(item.get("content", "")),
                        }
                    )

        except Exception as e:
            print(f"获取财联社新闻失败：{e}")

        return news_list[:limit]

    def _detect_sentiment(self, content: str) -> str:
        """简单情感检测"""
        positive_words = ["上涨", "大涨", "利好", "增长", "突破", "创新高", "强势"]
        negative_words = ["下跌", "大跌", "利空", "下滑", "暴跌", "创新低", "弱势"]

        content_lower = content.lower()

        pos_count = sum(1 for word in positive_words if word in content_lower)
        neg_count = sum(1 for word in negative_words if word in content_lower)

        if pos_count > neg_count:
            return "positive"
        elif neg_count > pos_count:
            return "negative"
        return "neutral"


class EBCrawler(NewsCrawler):
    """21 世纪经济报道爬虫"""

    def __init__(self, config: Dict = None):
        super().__init__(config or {"crawl_delay": 2.0})
        self.base_url = "https://www.21jingji.com"

    def get_news(self, symbol: str = None, limit: int = 20) -> List[Dict]:
        """
        获取 21 世纪经济报道新闻

        Args:
            symbol: 股票代码（可选）
            limit: 数量限制

        Returns:
            新闻列表
        """
        news_list = []

        try:
            html = self.fetch(self.base_url + "/finance/")
            if html:
                soup = BeautifulSoup(html, "html.parser")

                # 查找新闻条目
                for item in soup.find_all("div", class_="news-item"):
                    link = item.find("a")
                    if link:
                        title = link.get_text(strip=True)
                        href = link.get("href", "")

                        # 处理相对 URL
                        if href.startswith("/"):
                            href = self.base_url + href

                        news_list.append(
                            {
                                "title": title,
                                "url": href,
                                "source": "21 世纪经济报道",
                                "timestamp": datetime.now().isoformat(),
                                "sentiment": "neutral",
                            }
                        )

        except Exception as e:
            print(f"获取 21 世纪经济报道失败：{e}")

        return news_list[:limit]


class CompositeNewsCrawler:
    """组合新闻爬虫（聚合多个来源）"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.crawlers: List[NewsCrawler] = []

    def add_crawler(self, crawler: NewsCrawler) -> None:
        """添加爬虫"""
        self.crawlers.append(crawler)

    def get_all_news(self, symbol: str = None, limit_per_source: int = 10) -> List[Dict]:
        """
        从所有来源获取新闻

        Args:
            symbol: 股票代码
            limit_per_source: 每个来源的数量限制

        Returns:
            聚合的新闻列表
        """
        all_news = []

        for crawler in self.crawlers:
            try:
                news = crawler.get_news(symbol, limit_per_source)
                all_news.extend(news)
            except Exception as e:
                print(f"爬虫 {crawler.__class__.__name__} 失败：{e}")

        # 按时间排序
        all_news.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

        return all_news

    def get_sentiment_summary(self, news_list: List[Dict]) -> Dict[str, Any]:
        """
        获取情感摘要

        Args:
            news_list: 新闻列表

        Returns:
            情感摘要
        """
        if not news_list:
            return {"overall": "neutral", "positive": 0, "neutral": 0, "negative": 0}

        positive = sum(1 for n in news_list if n.get("sentiment") == "positive")
        negative = sum(1 for n in news_list if n.get("sentiment") == "negative")
        neutral = len(news_list) - positive - negative

        if positive > negative:
            overall = "positive"
        elif negative > positive:
            overall = "negative"
        else:
            overall = "neutral"

        return {
            "overall": overall,
            "positive": positive,
            "neutral": neutral,
            "negative": negative,
            "total": len(news_list),
        }
