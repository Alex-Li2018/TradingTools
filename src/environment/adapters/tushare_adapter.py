"""
Tushare Adapter - Tushare Pro 数据源适配器
"""

from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import pandas as pd
import time

from .base import BaseAdapter


class TushareAdapter(BaseAdapter):
    """Tushare Pro 数据源适配器"""

    def __init__(self, config: Optional[Dict] = None):
        super().__init__("tushare", config or {})
        self.token = self.config.get("token")
        self.qps_limit = self.config.get("qps_limit", 5)
        self.retry_times = self.config.get("retry_times", 3)
        self.pro = None
        self._last_request_time = 0

    def connect(self) -> bool:
        """连接到 Tushare"""
        try:
            import tushare as ts

            ts.set_token(self.token)
            self.pro = ts.pro_api()
            self._initialized = True
            return True
        except Exception as e:
            print(f"Tushare 连接失败：{e}")
            return False

    def disconnect(self) -> None:
        """断开连接"""
        self.pro = None
        self._initialized = False

    def _rate_limit(self) -> None:
        """QPS 限流"""
        min_interval = 1.0 / self.qps_limit
        elapsed = time.time() - self._last_request_time
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        self._last_request_time = time.time()

    def _retry_request(self, func, *args, **kwargs) -> Any:
        """重试请求"""
        for i in range(self.retry_times):
            try:
                self._rate_limit()
                return func(*args, **kwargs)
            except Exception as e:
                if i == self.retry_times - 1:
                    print(f"请求失败 (已重试{i}次): {e}")
                    raise
                time.sleep(1 * (i + 1))  # 指数退避
        return None

    def get_kline(
        self,
        symbol: str,
        timeframe: str = "daily",
        start: datetime = None,
        end: datetime = None,
    ) -> pd.DataFrame:
        """
        获取 K 线数据

        Args:
            symbol: 股票代码 (如 000001.SZ)
            timeframe: 时间周期 (1m/5m/15m/30m/60m/daily/weekly)
            start: 开始时间
            end: 结束时间

        Returns:
            DataFrame with columns: timestamp, open, high, low, close, volume, amount
        """
        if not self._initialized:
            raise RuntimeError("Tushare 未连接")

        if not self.validate_symbol(symbol):
            raise ValueError(f"无效的股票代码：{symbol}")

        # 默认时间范围（最近 1 年）
        if end is None:
            end = datetime.now()
        if start is None:
            start = end - timedelta(days=365)

        def _fetch_daily():
            return self.pro.daily(
                ts_code=symbol,
                start_date=start.strftime("%Y%m%d"),
                end_date=end.strftime("%Y%m%d"),
            )

        def _fetch_weekly():
            return self.pro.weekly(
                ts_code=symbol,
                start_date=start.strftime("%Y%m%d"),
                end_date=end.strftime("%Y%m%d"),
            )

        try:
            if timeframe in ["1m", "5m", "15m", "30m", "60m"]:
                # 分钟线数据
                freq_map = {"1m": "1min", "5m": "5min", "15m": "15min", "30m": "30min", "60m": "60min"}
                df = self._retry_request(
                    self.pro.min,
                    ts_code=symbol,
                    freq=freq_map.get(timeframe, "1min"),
                    start_date=start.strftime("%Y%m%d"),
                    end_date=end.strftime("%Y%m%d"),
                )
            elif timeframe == "weekly":
                df = self._retry_request(_fetch_weekly)
            else:  # daily
                df = self._retry_request(_fetch_daily)

            if df is None or df.empty:
                return pd.DataFrame()

            # 数据清洗和格式转换
            df["timestamp"] = pd.to_datetime(df.get("trade_date") or df.get("trade_time"))
            df = df.rename(
                columns={
                    "open": "open",
                    "high": "high",
                    "low": "low",
                    "close": "close",
                    "vol": "volume",
                    "amount": "amount",
                }
            )
            df = df[["timestamp", "open", "high", "low", "close", "volume", "amount"]]
            df = df.sort_values("timestamp")

            return df
        except Exception as e:
            print(f"获取 K 线数据失败：{e}")
            return pd.DataFrame()

    def get_financials(self, symbol: str, report_type: str = "all") -> Dict[str, Any]:
        """
        获取财务数据

        Args:
            symbol: 股票代码
            report_type: 报表类型 (balance/income/cashflow/all)

        Returns:
            财务数据字典
        """
        if not self._initialized:
            raise RuntimeError("Tushare 未连接")

        result = {}

        try:
            if report_type in ["balance", "all"]:
                df = self.pro.fina_indicator(ts_code=symbol)
                if not df.empty:
                    result["balance"] = df.iloc[0].to_dict()

            if report_type in ["income", "all"]:
                df = self.pro.income(ts_code=symbol, limit=1)
                if not df.empty:
                    result["income"] = df.iloc[0].to_dict()

            if report_type in ["cashflow", "all"]:
                df = self.pro.cashflow(ts_code=symbol, limit=1)
                if not df.empty:
                    result["cashflow"] = df.iloc[0].to_dict()

            return result
        except Exception as e:
            print(f"获取财务数据失败：{e}")
            return {}

    def get_capital_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """
        获取资金流向数据

        Args:
            symbol: 股票代码
            days: 天数

        Returns:
            资金流向数据
        """
        if not self._initialized:
            raise RuntimeError("Tushare 未连接")

        try:
            # 个股资金流向
            df = self.pro.moneyflow(ts_code=symbol)
            if df is None or df.empty:
                return {}

            df = df.head(days)
            return {
                "symbol": symbol,
                "days": days,
                "data": df.to_dict("records"),
                "summary": {
                    "avg_buy_sm_amount": df["buy_sm_amount"].mean() if "buy_sm_amount" in df.columns else 0,
                    "avg_sell_sm_amount": df["sell_sm_amount"].mean() if "sell_sm_amount" in df.columns else 0,
                    "net_inflow": (df["buy_sm_amount"] - df["sell_sm_amount"]).sum() if "buy_sm_amount" in df.columns else 0,
                },
            }
        except Exception as e:
            print(f"获取资金流向数据失败：{e}")
            return {}

    def get_northbound_flow(self, symbol: str, days: int = 10) -> Dict[str, Any]:
        """
        获取北向资金持股数据

        Args:
            symbol: 股票代码
            days: 天数

        Returns:
            北向资金数据
        """
        if not self._initialized:
            raise RuntimeError("Tushare 未连接")

        try:
            df = self.pro.hk_hold(ts_code=symbol)
            if df is None or df.empty:
                return {}

            df = df.head(days)
            return {
                "symbol": symbol,
                "data": df.to_dict("records"),
                "latest_hold": df.iloc[0]["hold_vol"] if "hold_vol" in df.columns else 0,
                "hold_change": (df.iloc[0]["hold_vol"] - df.iloc[-1]["hold_vol"]) if len(df) > 1 else 0,
            }
        except Exception as e:
            print(f"获取北向资金数据失败：{e}")
            return {}

    def get_news(self, symbol: str, start: datetime = None, end: datetime = None) -> List[Dict]:
        """
        获取新闻数据（Tushare 财经新闻）

        Args:
            symbol: 股票代码
            start: 开始时间
            end: 结束时间

        Returns:
            新闻列表
        """
        if not self._initialized:
            raise RuntimeError("Tushare 未连接")

        if end is None:
            end = datetime.now()
        if start is None:
            start = end - timedelta(days=7)

        try:
            df = self.pro.news(start=start.strftime("%Y-%m-%d %H:%M:%S"), end=end.strftime("%Y-%m-%d %H:%M:%S"))
            if df is None or df.empty:
                return []

            return df.to_dict("records")
        except Exception as e:
            print(f"获取新闻数据失败：{e}")
            return []

    def get_realtime_quote(self, symbol: str) -> Dict[str, Any]:
        """获取实时行情"""
        if not self._initialized:
            raise RuntimeError("Tushare 未连接")

        try:
            df = self.pro.quote(ts_code=symbol)
            if df is None or df.empty:
                return {}
            return df.iloc[0].to_dict()
        except Exception as e:
            print(f"获取实时行情失败：{e}")
            return {}

    def get_stock_list(self) -> List[Dict]:
        """获取股票列表"""
        if not self._initialized:
            raise RuntimeError("Tushare 未连接")

        try:
            df = self.pro.stock_basic(list_status="L")
            if df is None or df.empty:
                return []
            return df.to_dict("records")
        except Exception as e:
            print(f"获取股票列表失败：{e}")
            return []

    def get_trade_calendar(self, start: datetime, end: datetime) -> List[str]:
        """获取交易日历"""
        if not self._initialized:
            raise RuntimeError("Tushare 未连接")

        try:
            df = self.pro.trade_cal(exchange="SSE", start_date=start.strftime("%Y%m%d"), end_date=end.strftime("%Y%m%d"))
            if df is None or df.empty:
                return []
            trade_days = df[df["is_open"] == 1]["cal_date"].tolist()
            return [datetime.strptime(d, "%Y%m%d").strftime("%Y-%m-%d") for d in trade_days]
        except Exception as e:
            print(f"获取交易日历失败：{e}")
            return []
