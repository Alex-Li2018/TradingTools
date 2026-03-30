"""
QQ Adapter - 腾讯财经数据源适配器
提供实时行情数据，作为新浪财经的备用数据源
"""

import requests
from datetime import datetime
from typing import Optional, List, Dict, Any
import pandas as pd

from .base import BaseAdapter


class QQAdapter(BaseAdapter):
    """腾讯财经数据源适配器"""

    def __init__(self, config: Optional[Dict] = None):
        super().__init__("qq", config or {})
        self.base_url = "http://qt.gtimg.cn"

    def connect(self) -> bool:
        """连接到腾讯财经"""
        # 腾讯财经不需要显式连接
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
        腾讯财经主要提供实时行情，K 线数据能力有限
        返回空 DataFrame，建议使用 Tushare 获取 K 线
        """
        return pd.DataFrame()

    def get_realtime_quote(self, symbol: str) -> Dict[str, Any]:
        """获取实时行情"""
        if not self._initialized:
            raise RuntimeError("QQ 未连接")

        # 转换股票代码格式
        qq_code = self._convert_symbol(symbol)

        try:
            url = f"{self.base_url}/q={qq_code}"
            headers = {
                "Referer": "https://stockapp.finance.qq.com/",
                "User-Agent": "Mozilla/5.0",
            }
            response = requests.get(url, headers=headers, timeout=5)
            response.raise_for_status()

            # 解析返回数据
            # 格式：v_sh600000="51~浦发银行~600000~7.53~7.51~7.53~..."
            content = response.text
            if "=" in content and "~" in content:
                data_part = content.split("=")[1].strip('"').strip("'")
                fields = data_part.split("~")

                if len(fields) >= 50:
                    # 腾讯财经字段说明：
                    # 0: 类型，1: 名称，2: 代码，3: 当前价，4: 昨收，5: 今开，6: 成交量 (手),
                    # 7: 外盘，8: 内盘，9: 买一，10: 买一量，11: 买二，12: 买二量，
                    # 13: 买三，14: 买三量，15: 买四，16: 买四量，17: 买五，18: 买五量，
                    # 19: 卖一，20: 卖一量，21: 卖二，22: 卖二量，23: 卖三，24: 卖三量，
                    # 25: 卖四，26: 卖四量，27: 卖五，28: 卖五量，29: 今低，30: 今高，
                    # 31: 流通市值，32: 总市值，33: 市盈率，34: 量比，35: 涨跌幅，36: 涨跌额
                    # 注意：有些字段可能包含复合数据如 "10.99/632522/696208267"，需要解析第一个值
                    def safe_float(val, idx=0):
                        if not val:
                            return 0
                        # 处理复合字段
                        if "/" in val:
                            val = val.split("/")[idx]
                        try:
                            return float(val)
                        except:
                            return 0

                    return {
                        "symbol": symbol,
                        "name": fields[1] if fields[1] else "",
                        "current": safe_float(fields[3]),
                        "pre_close": safe_float(fields[4]),
                        "open": safe_float(fields[5]),
                        "high": safe_float(fields[30]),
                        "low": safe_float(fields[29]),
                        "volume": safe_float(fields[6]) * 100,  # 手转股
                        "turnover": 0,  # 腾讯财经未直接提供成交额
                        "bid": safe_float(fields[9]),
                        "ask": safe_float(fields[19]),
                        "change_percent": safe_float(fields[35]),
                        "change": safe_float(fields[36]),
                        "pe_ratio": safe_float(fields[33]),
                        "volume_ratio": safe_float(fields[34]),
                        "timestamp": datetime.now(),
                    }
            return {}
        except Exception as e:
            print(f"获取实时行情失败：{e}")
            return {}

    def get_level2_quote(self, symbol: str) -> Dict[str, Any]:
        """获取 Level2 行情（五档盘口）"""
        if not self._initialized:
            raise RuntimeError("QQ 未连接")

        qq_code = self._convert_symbol(symbol)

        try:
            url = f"{self.base_url}/q={qq_code}"
            headers = {
                "Referer": "https://stockapp.finance.qq.com/",
                "User-Agent": "Mozilla/5.0",
            }
            response = requests.get(url, headers=headers, timeout=5)
            response.raise_for_status()

            content = response.text
            if "=" in content and "~" in content:
                data_part = content.split("=")[1].strip('"').strip("'")
                fields = data_part.split("~")

                if len(fields) >= 50:
                    return {
                        "symbol": symbol,
                        "bid1": {"price": float(fields[9]) if fields[9] else 0, "volume": int(float(fields[10]) * 100) if fields[10] else 0},
                        "bid2": {"price": float(fields[11]) if fields[11] else 0, "volume": int(float(fields[12]) * 100) if fields[12] else 0},
                        "bid3": {"price": float(fields[13]) if fields[13] else 0, "volume": int(float(fields[14]) * 100) if fields[14] else 0},
                        "bid4": {"price": float(fields[15]) if fields[15] else 0, "volume": int(float(fields[16]) * 100) if fields[16] else 0},
                        "bid5": {"price": float(fields[17]) if fields[17] else 0, "volume": int(float(fields[18]) * 100) if fields[18] else 0},
                        "ask1": {"price": float(fields[19]) if fields[19] else 0, "volume": int(float(fields[20]) * 100) if fields[20] else 0},
                        "ask2": {"price": float(fields[21]) if fields[21] else 0, "volume": int(float(fields[22]) * 100) if fields[22] else 0},
                        "ask3": {"price": float(fields[23]) if fields[23] else 0, "volume": int(float(fields[24]) * 100) if fields[24] else 0},
                        "ask4": {"price": float(fields[25]) if fields[25] else 0, "volume": int(float(fields[26]) * 100) if fields[26] else 0},
                        "ask5": {"price": float(fields[27]) if fields[27] else 0, "volume": int(float(fields[28]) * 100) if fields[28] else 0},
                    }
            return {}
        except Exception as e:
            print(f"获取 Level2 行情失败：{e}")
            return {}

    def get_financials(self, symbol: str, report_type: str) -> Dict[str, Any]:
        """腾讯财经不提供完整财务数据 API"""
        return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """腾讯财经不提供完整资金流向 API"""
        return {}

    def get_news(self, symbol: str, start: datetime, end: datetime) -> List[Dict]:
        """腾讯财经不提供新闻 API"""
        return []

    def _convert_symbol(self, symbol: str) -> str:
        """转换股票代码为腾讯财经格式"""
        if symbol.endswith(".SH"):
            return "sh" + symbol.replace(".SH", "")
        elif symbol.endswith(".SZ"):
            return "sz" + symbol.replace(".SZ", "")
        return symbol
