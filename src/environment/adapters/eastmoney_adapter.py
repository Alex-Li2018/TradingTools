"""
EastMoney Adapter - 东方财富网数据源适配器
提供 K 线数据、实时行情数据
"""

import requests
import time
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import pandas as pd

from .base import BaseAdapter


class EastMoneyAdapter(BaseAdapter):
    """东方财富网数据源适配器"""

    def __init__(self, config: Optional[Dict] = None):
        super().__init__("eastmoney", config or {})
        self.kline_url = "https://push2his.eastmoney.com"
        self.quote_url = "https://push2.eastmoney.com"
        self.last_request_time = 0
        self.min_interval = 1.0  # 最小请求间隔 1 秒

    def connect(self) -> bool:
        """连接到东方财富"""
        try:
            headers = self._get_headers()
            response = requests.get(f"{self.quote_url}/api/qt/stock/get?secid=1.600000",
                                   headers=headers, timeout=20)
            if response.status_code == 200:
                self._initialized = True
                return True
            return False
        except Exception as e:
            print(f"东方财富连接失败：{e}")
            return False

    def disconnect(self) -> None:
        """断开连接"""
        self._initialized = False

    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://quote.eastmoney.com/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        }

    def _request_with_retry(self, url: str, params: dict = None, headers: dict = None, timeout: int = 30, retry: int = 3):
        """带重试的请求"""
        for i in range(retry):
            try:
                response = requests.get(url, params=params, headers=headers, timeout=timeout)
                response.raise_for_status()
                return response
            except Exception as e:
                if i == retry - 1:
                    raise
                time.sleep(1 * (i + 1))
        return None

    def _rate_limit(self) -> None:
        """限流控制"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()

    def _convert_symbol(self, symbol: str) -> str:
        """
        转换股票代码为东方财富格式
        东方财富格式：市场代码。股票代码
        1 = 沪市，0 = 深市
        """
        if symbol.endswith(".SH"):
            return f"1.{symbol.replace('.SH', '')}"
        elif symbol.endswith(".SZ"):
            return f"0.{symbol.replace('.SZ', '')}"
        return symbol

    def get_kline(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """获取 K 线数据"""
        if not self._initialized:
            raise RuntimeError("东方财富未连接")

        secid = self._convert_symbol(symbol)

        # 时间周期映射
        kline_map = {
            "1m": "100",
            "5m": "101",
            "15m": "102",
            "30m": "103",
            "60m": "104",
            "daily": "101",
            "weekly": "102",
            "monthly": "103",
        }

        try:
            self._rate_limit()

            url = f"{self.kline_url}/api/qt/stock/kline/get"
            params = {
                "secid": secid,
                "klt": kline_map.get(timeframe, "101"),
                "fqt": "1",  # 前复权
                "beg": start.strftime("%Y%m%d"),
                "end": end.strftime("%Y%m%d"),
                "fields1": "f1,f2,f3,f4,f5,f6",
                "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            }

            headers = self._get_headers()
            response = requests.get(url, params=params, headers=headers, timeout=15)
            response.raise_for_status()

            data = response.json()

            if data.get("data") is None or data["data"].get("klines") is None:
                return pd.DataFrame()

            klines = data["data"]["klines"]
            data_list = []

            for line in klines:
                fields = line.split(",")
                if len(fields) >= 11:
                    data_list.append({
                        "timestamp": pd.to_datetime(fields[0]),
                        "open": float(fields[1]) if fields[1] else 0,
                        "high": float(fields[2]) if fields[2] else 0,
                        "low": float(fields[3]) if fields[3] else 0,
                        "close": float(fields[4]) if fields[4] else 0,
                        "volume": float(fields[5]) if fields[5] else 0,
                        "amount": float(fields[6]) if fields[6] else 0,
                    })

            df = pd.DataFrame(data_list)
            return df.sort_values("timestamp")

        except Exception as e:
            print(f"获取 K 线数据失败：{e}")
            return pd.DataFrame()

    def get_realtime_quote(self, symbol: str) -> Dict[str, Any]:
        """获取实时行情"""
        if not self._initialized:
            raise RuntimeError("东方财富未连接")

        secid = self._convert_symbol(symbol)

        try:
            self._rate_limit()

            url = f"{self.quote_url}/api/qt/stock/get"
            params = {
                "secid": secid,
                "fields": "f43,f57,f58,f169,f170,f46,f44,f51,f168,f47,f164,f116,f60,f45,f52,f50,f171,f54,f167,f117,f71,f163,f166,f165",
            }

            headers = self._get_headers()
            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()

            data = response.json()

            if data.get("data") is None:
                return {}

            quote = data["data"]

            # 价格字段需要除以 100
            return {
                "symbol": symbol,
                "name": quote.get("f58", ""),
                "current": quote.get("f43", 0) / 100,
                "pre_close": quote.get("f60", 0) / 100,
                "open": quote.get("f46", 0) / 100,
                "high": quote.get("f44", 0) / 100,
                "low": quote.get("f47", 0) / 100,
                "volume": quote.get("f45", 0),
                "amount": quote.get("f48", quote.get("f116", 0)),
                "pe_ratio": quote.get("f164", 0),
                "pb_ratio": quote.get("f163", 0),
                "total_mv": quote.get("f116", 0),
                "circ_mv": quote.get("f117", 0),
                "turnover_rate": quote.get("f168", 0) / 100,
                "timestamp": datetime.now(),
            }

        except Exception as e:
            print(f"获取实时行情失败：{e}")
            return {}

    def get_level2_quote(self, symbol: str) -> Dict[str, Any]:
        """获取 Level2 行情（五档盘口）"""
        if not self._initialized:
            raise RuntimeError("东方财富未连接")

        secid = self._convert_symbol(symbol)

        try:
            self._rate_limit()

            url = f"{self.quote_url}/api/qt/stock/get"
            params = {
                "secid": secid,
                "fltt": "2",
                "invt": "2",
                "fields": "f500,f501,f502,f503,f504,f505,f506,f507,f508,f509,f510,f511,f512,f513,f514,f515,f516,f517,f518,f519",
            }

            headers = self._get_headers()
            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()

            data = response.json()

            if data.get("data") is None:
                return {}

            quote = data["data"]

            # 五档盘口数据字段
            result = {"symbol": symbol}

            for i in range(1, 6):
                bid_price = quote.get(f"f{500 + (i-1)*2}", 0) / 100
                bid_vol = quote.get(f"f{500 + (i-1)*2 + 1}", 0)
                ask_price = quote.get(f"f{510 + (i-1)*2}", 0) / 100
                ask_vol = quote.get(f"f{510 + (i-1)*2 + 1}", 0)
                result[f"bid{i}"] = {"price": bid_price, "volume": bid_vol}
                result[f"ask{i}"] = {"price": ask_price, "volume": ask_vol}

            return result

        except Exception as e:
            print(f"获取 Level2 行情失败：{e}")
            return {}

    def get_financials(self, symbol: str, report_type: str) -> Dict[str, Any]:
        """东方财富不提供完整财务数据 API"""
        return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """
        获取资金流向数据（简化版）
        注意：此功能可能需要付费 API 或更高权限
        """
        if not self._initialized:
            raise RuntimeError("东方财富未连接")

        # 目前返回空数据，后续可接入付费 API
        print("东方财富资金流向 API 暂未实现，返回空数据")
        return {}

    def get_northbound_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """
        获取北向资金持股数据（简化版）
        """
        if not self._initialized:
            raise RuntimeError("东方财富未连接")

        # 目前返回空数据，后续可接入付费 API
        print("东方财富北向资金 API 暂未实现，返回空数据")
        return {}

    def get_news(self, symbol: str, start: datetime, end: datetime) -> List[Dict]:
        """东方财富不提供新闻 API"""
        return []

    def get_stock_list(self) -> List[Dict]:
        """
        获取 A 股股票列表

        Returns:
            股票列表
        """
        if not self._initialized:
            raise RuntimeError("东方财富未连接")

        try:
            self._rate_limit()

            url = f"{self.quote_url}/api/qt/clist/get"
            params = {
                "pn": "1",
                "pz": "5000",
                "po": "1",
                "np": "1",
                "ut": "bd1d9ddb04089700cf9c27f6f7426281",
                "fltt": "2",
                "invt": "2",
                "fid": "f3",
                "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23",
                "fields": "f12,f14,f45,f46",
            }

            headers = self._get_headers()
            response = requests.get(url, params=params, headers=headers, timeout=15)
            response.raise_for_status()

            data = response.json()

            if data.get("data") is None or data["data"].get("diff") is None:
                return []

            result = []
            for item in data["data"]["diff"]:
                result.append({
                    "code": item.get("f12", ""),
                    "name": item.get("f14", ""),
                    "pe_ratio": item.get("f45", 0),
                    "pb_ratio": item.get("f46", 0),
                })

            return result

        except Exception as e:
            print(f"获取股票列表失败：{e}")
            return []
