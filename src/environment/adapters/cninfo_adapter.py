"""
CnInfo Adapter - 巨潮资讯数据源适配器
提供上市公司公告数据，证监会指定信息披露平台
"""

import requests
import time
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import pandas as pd

from .base import BaseAdapter


class CnInfoAdapter(BaseAdapter):
    """巨潮资讯数据源适配器"""

    def __init__(self, config: Optional[Dict] = None):
        super().__init__("cninfo", config or {})
        self.base_url = "http://www.cninfo.com.cn"
        self.api_url = "http://www.cninfo.com.cn/new/hisAnnouncement/query"
        self.last_request_time = 0
        self.min_interval = 2.0  # 最小请求间隔 2 秒，避免反爬

    def connect(self) -> bool:
        """连接到巨潮资讯"""
        try:
            # 测试连接
            headers = self._get_headers()
            response = requests.get(self.base_url, headers=headers, timeout=10)
            if response.status_code == 200:
                self._initialized = True
                return True
            return False
        except Exception as e:
            print(f"巨潮资讯连接失败：{e}")
            return False

    def disconnect(self) -> None:
        """断开连接"""
        self._initialized = False

    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Origin": "http://www.cninfo.com.cn",
            "Referer": "http://www.cninfo.com.cn/new/commonGoal/index.html",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "X-Requested-With": "XMLHttpRequest",
        }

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
        """巨潮资讯不提供 K 线数据"""
        return pd.DataFrame()

    def get_financials(self, symbol: str, report_type: str) -> Dict[str, Any]:
        """巨潮资讯不提供财务数据 API"""
        return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """巨潮资讯不提供资金流向数据"""
        return {}

    def get_news(self, symbol: str, start: datetime = None, end: datetime = None) -> List[Dict]:
        """
        获取公司公告数据

        Args:
            symbol: 股票代码
            start: 开始时间
            end: 结束时间

        Returns:
            公告列表
        """
        if not self._initialized:
            raise RuntimeError("巨潮资讯未连接")

        if end is None:
            end = datetime.now()
        if start is None:
            start = end - timedelta(days=30)

        announcements = []

        try:
            self._rate_limit()

            # 构造请求参数
            data = {
                "stock": symbol,
                "trade": "",
                "column": "szse_sse",
                "tabName": "fulltext",
                "plate": "",
                "sortBy": "announceTime",
                "order": "desc",
                "pageNum": "1",
                "pageSize": "30",
            }

            headers = self._get_headers()
            response = requests.post(self.api_url, data=data, headers=headers, timeout=10)
            response.raise_for_status()

            json_response = response.json()

            if json_response.get("announcements") is None:
                return []

            ann_list = json_response["announcements"]

            for ann in ann_list:
                announce_time = ann.get("announceTime", 0)
                # 时间戳转换为 datetime
                if announce_time > 0:
                    pub_datetime = datetime.fromtimestamp(announce_time / 1000)
                else:
                    pub_datetime = datetime.now()

                # 时间范围过滤
                if pub_datetime < start or pub_datetime > end:
                    continue

                announcements.append({
                    "source": "巨潮资讯",
                    "title": ann.get("announcementTitle", ""),
                    "type": ann.get("announcementType", ""),
                    "url": f"{self.base_url}/new/disclosure/detail/index.html?announceId={ann.get('id', '')}",
                    "publish_time": pub_datetime,
                    "category": "公告",
                    "symbol": symbol,
                })

        except Exception as e:
            print(f"获取公告数据失败：{e}")

        return announcements

    def get_announcement_by_type(
        self,
        symbol: str,
        ann_type: str = "regular",
        limit: int = 20
    ) -> List[Dict]:
        """
        按类型获取公告

        Args:
            symbol: 股票代码
            ann_type: 公告类型 (regular/irregular/credit/trading)
                - regular: 定期报告
                - irregular: 临时公告
                - credit: 发行可转债相关
                - trading: 停复牌公告
            limit: 返回数量限制

        Returns:
            公告列表
        """
        if not self._initialized:
            raise RuntimeError("巨潮资讯未连接")

        announcements = []

        try:
            self._rate_limit()

            # 栏目映射
            column_map = {
                "regular": "szse_sse",
                "irregular": "szse_sse",
                "credit": "bond",
                "trading": "suspend",
            }

            data = {
                "stock": symbol,
                "column": column_map.get(ann_type, "szse_sse"),
                "tabName": "fulltext",
                "sortBy": "announceTime",
                "order": "desc",
                "pageNum": "1",
                "pageSize": str(limit),
            }

            headers = self._get_headers()
            response = requests.post(self.api_url, data=data, headers=headers, timeout=10)
            response.raise_for_status()

            json_response = response.json()

            if json_response.get("announcements") is None:
                return []

            ann_list = json_response["announcements"]

            for ann in ann_list:
                announce_time = ann.get("announceTime", 0)
                if announce_time > 0:
                    pub_datetime = datetime.fromtimestamp(announce_time / 1000)
                else:
                    pub_datetime = datetime.now()

                announcements.append({
                    "source": "巨潮资讯",
                    "title": ann.get("announcementTitle", ""),
                    "type": ann.get("announcementType", ""),
                    "url": f"{self.base_url}/new/disclosure/detail/index.html?announceId={ann.get('id', '')}",
                    "publish_time": pub_datetime,
                    "category": ann_type,
                    "symbol": symbol,
                })

        except Exception as e:
            print(f"获取公告数据失败：{e}")

        return announcements

    def get_latest_announcements(self, limit: int = 50) -> List[Dict]:
        """
        获取最新公告

        Args:
            limit: 返回数量限制

        Returns:
            公告列表
        """
        if not self._initialized:
            raise RuntimeError("巨潮资讯未连接")

        announcements = []

        try:
            self._rate_limit()

            data = {
                "stock": "",
                "column": "szse_sse",
                "tabName": "fulltext",
                "sortBy": "announceTime",
                "order": "desc",
                "pageNum": "1",
                "pageSize": str(limit),
            }

            headers = self._get_headers()
            response = requests.post(self.api_url, data=data, headers=headers, timeout=10)
            response.raise_for_status()

            json_response = response.json()

            if json_response.get("announcements") is None:
                return []

            ann_list = json_response["announcements"]

            for ann in ann_list:
                announce_time = ann.get("announceTime", 0)
                if announce_time > 0:
                    pub_datetime = datetime.fromtimestamp(announce_time / 1000)
                else:
                    pub_datetime = datetime.now()

                announcements.append({
                    "source": "巨潮资讯",
                    "title": ann.get("announcementTitle", ""),
                    "type": ann.get("announcementType", ""),
                    "url": f"{self.base_url}/new/disclosure/detail/index.html?announceId={ann.get('id', '')}",
                    "publish_time": pub_datetime,
                    "category": "公告",
                    "symbol": ann.get("secCode", ""),
                })

        except Exception as e:
            print(f"获取最新公告失败：{e}")

        return announcements

    def get_realtime_quote(self, symbol: str) -> Dict[str, Any]:
        """巨潮资讯不提供实时行情"""
        return {}
