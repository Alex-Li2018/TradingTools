"""
Baostock Adapter - Baostock 数据源适配器
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
import pandas as pd

from .base import BaseAdapter


class BaostockAdapter(BaseAdapter):
    """Baostock 数据源适配器"""

    def __init__(self, config: Optional[Dict] = None):
        super().__init__("baostock", config)
        self.session = None

    def connect(self) -> bool:
        """连接到 Baostock"""
        try:
            import baostock as bs

            self.session = bs.login()
            self._initialized = True
            return True
        except Exception as e:
            print(f"Baostock 连接失败：{e}")
            return False

    def disconnect(self) -> None:
        """断开连接"""
        if self.session:
            import baostock as bs

            bs.logout()
        self.session = None
        self._initialized = False

    def get_kline(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """获取 K 线数据"""
        if not self._initialized:
            raise RuntimeError("Baostock 未连接")

        # 转换股票代码格式
        # Baostock 格式：市场代码。股票代码 (如 sh.600000)
        if symbol.endswith(".SH"):
            ts_code = "sh." + symbol.replace(".SH", "")
        elif symbol.endswith(".SZ"):
            ts_code = "sz." + symbol.replace(".SZ", "")
        else:
            ts_code = symbol.lower()

        try:
            import baostock as bs

            # 获取日线数据
            rs = bs.query_history_k_data_plus(
                ts_code,
                "date,time,open,high,low,close,volume,amount,turn",
                start_date=start.strftime("%Y-%m-%d"),
                end_date=end.strftime("%Y-%m-%d"),
                frequency="d",
                adjustflag="3",
            )

            data_list = []
            while rs.next():
                data_list.append(rs.get_row_data())

            if not data_list:
                return pd.DataFrame()

            columns = rs.fields
            df = pd.DataFrame(data_list, columns=columns)

            # 数据清洗
            df["timestamp"] = pd.to_datetime(df["date"] + " " + df["time"])
            df = df.rename(
                columns={
                    "open": "open",
                    "high": "high",
                    "low": "low",
                    "close": "close",
                    "volume": "volume",
                    "amount": "amount",
                }
            )
            df = df[["timestamp", "open", "high", "low", "close", "volume", "amount"]]
            df = df.sort_values("timestamp")

            return df
        except Exception as e:
            print(f"获取 K 线数据失败：{e}")
            return pd.DataFrame()

    def get_financials(self, symbol: str, report_type: str) -> Dict[str, Any]:
        """获取财务数据"""
        # TODO: 实现
        return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """获取资金流向数据"""
        # TODO: 实现
        return {}

    def get_news(self, symbol: str, start: datetime, end: datetime) -> List[Dict]:
        """获取新闻数据"""
        # Baostock 不提供新闻数据
        return []
