"""
Sina Adapter - 新浪财经数据源适配器
提供实时行情数据
"""

import requests
from datetime import datetime
from typing import Optional, List, Dict, Any
import pandas as pd

from .base import BaseAdapter


class SinaAdapter(BaseAdapter):
    """新浪财经数据源适配器"""

    def __init__(self, config: Optional[Dict] = None):
        super().__init__("sina", config)
        self.base_url = "https://hq.sinajs.cn"

    def connect(self) -> bool:
        """连接到新浪财经"""
        # 新浪财经不需要显式连接
        self._initialized = True
        return True

    def disconnect(self) -> None:
        """断开连接"""
        self._initialized = False

    def get_kline(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """
        新浪财经主要提供实时行情，K 线数据能力有限
        这里返回空 DataFrame，建议使用 Tushare 获取 K 线
        """
        return pd.DataFrame()

    def get_realtime_quote(self, symbol: str) -> Dict[str, Any]:
        """获取实时行情"""
        if not self._initialized:
            raise RuntimeError("Sina 未连接")

        # 转换股票代码格式
        sina_code = self._convert_symbol(symbol)

        try:
            url = f"{self.base_url}?list={sina_code}"
            headers = {
                "Referer": "https://finance.sina.com.cn/",
                "User-Agent": "Mozilla/5.0",
            }
            response = requests.get(url, headers=headers, timeout=5)
            response.raise_for_status()

            # 解析返回数据
            # 格式：var hq_str_sz000001="平安银行，12.50,12.30,12.60,..."
            content = response.text
            if "=" in content:
                data_part = content.split("=")[1].strip('"').strip("'")
                fields = data_part.split(",")

                if len(fields) >= 32:
                    return {
                        "symbol": symbol,
                        "name": fields[0],
                        "open": float(fields[1]) if fields[1] else 0,
                        "high": float(fields[2]) if fields[2] else 0,
                        "low": float(fields[3]) if fields[3] else 0,
                        "close": float(fields[4]) if fields[4] else 0,  # 当前价
                        "pre_close": float(fields[5]) if fields[5] else 0,
                        "volume": float(fields[8]) if fields[8] else 0,
                        "amount": float(fields[9]) if fields[9] else 0,
                        "bid": float(fields[11]) if fields[11] else 0,
                        "ask": float(fields[13]) if fields[13] else 0,
                        "timestamp": datetime.now(),
                    }
            return {}
        except Exception as e:
            print(f"获取实时行情失败：{e}")
            return {}

    def get_level2_quote(self, symbol: str) -> Dict[str, Any]:
        """获取 Level2 行情（五档盘口）"""
        if not self._initialized:
            raise RuntimeError("Sina 未连接")

        sina_code = self._convert_symbol(symbol)

        try:
            url = f"{self.base_url}?list={sina_code}"
            headers = {
                "Referer": "https://finance.sina.com.cn/",
                "User-Agent": "Mozilla/5.0",
            }
            response = requests.get(url, headers=headers, timeout=5)
            response.raise_for_status()

            content = response.text
            if "=" in content:
                data_part = content.split("=")[1].strip('"').strip("'")
                fields = data_part.split(",")

                if len(fields) >= 32:
                    return {
                        "symbol": symbol,
                        "bid1": {"price": float(fields[11]), "volume": int(fields[10])},
                        "bid2": {"price": float(fields[15]), "volume": int(fields[14])},
                        "bid3": {"price": float(fields[17]), "volume": int(fields[16])},
                        "bid4": {"price": float(fields[19]), "volume": int(fields[18])},
                        "bid5": {"price": float(fields[21]), "volume": int(fields[20])},
                        "ask1": {"price": float(fields[13]), "volume": int(fields[12])},
                        "ask2": {"price": float(fields[23]), "volume": int(fields[22])},
                        "ask3": {"price": float(fields[25]), "volume": int(fields[24])},
                        "ask4": {"price": float(fields[27]), "volume": int(fields[26])},
                        "ask5": {"price": float(fields[29]), "volume": int(fields[28])},
                    }
            return {}
        except Exception as e:
            print(f"获取 Level2 行情失败：{e}")
            return {}

    def get_financials(self, symbol: str, report_type: str) -> Dict[str, Any]:
        """新浪财经不提供完整财务数据"""
        return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """新浪财经不提供完整资金流向"""
        return {}

    def get_news(self, symbol: str, start: datetime, end: datetime) -> List[Dict]:
        """获取新闻数据（需另外实现）"""
        # TODO: 实现新闻爬取
        return []

    def _convert_symbol(self, symbol: str) -> str:
        """转换股票代码为新浪财经格式"""
        if symbol.endswith(".SH"):
            return "sh" + symbol.replace(".SH", "")
        elif symbol.endswith(".SZ"):
            return "sz" + symbol.replace(".SZ", "")
        return symbol
