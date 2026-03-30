"""
Market Rules Engine - 市场规则引擎
处理 A 股市场规则约束
"""

from datetime import datetime, time
from typing import Optional, Dict, Any
from enum import Enum


class BoardType(Enum):
    """板块类型"""
    MAIN = "main"  # 主板
    STAR = "star"  # 科创板
    CHINEXT = "chi_next"  # 创业板
    ST = "st"  # ST 股


class MarketRulesEngine:
    """市场规则引擎"""

    # 涨跌停限制
    PRICE_LIMITS = {
        BoardType.MAIN: 0.10,
        BoardType.STAR: 0.20,
        BoardType.CHINEXT: 0.20,
        BoardType.ST: 0.05,
    }

    # 交易时间
    TRADING_HOURS = {
        "morning_start": time(9, 30),
        "morning_end": time(11, 30),
        "afternoon_start": time(13, 0),
        "afternoon_end": time(15, 0),
    }

    # 集合竞价时间
    CALL_AUCTION_HOURS = {
        "start": time(9, 15),
        "end": time(9, 25),
    }

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.holidays = self.config.get("holidays", [])
        self._stock_info_cache = {}

    def get_board_type(self, symbol: str) -> BoardType:
        """
        判断股票所属板块

        Args:
            symbol: 股票代码 (如 600036.SH)

        Returns:
            BoardType
        """
        if not symbol.endswith(".SH") and not symbol.endswith(".SZ"):
            raise ValueError("无效的股票代码格式")

        code = symbol[:6]

        # 科创板：688 开头
        if code.startswith("688"):
            return BoardType.STAR

        # 创业板：300/301 开头
        if code.startswith("300") or code.startswith("301"):
            return BoardType.CHINEXT

        # ST 股：名称包含 ST
        # 这里简化处理，实际需要查询股票信息
        if "ST" in symbol.upper():
            return BoardType.ST

        # 默认主板
        return BoardType.MAIN

    def get_price_limit(self, symbol: str) -> float:
        """
        获取股票涨跌停限制

        Args:
            symbol: 股票代码

        Returns:
            涨跌停比例 (如 0.10 表示 10%)
        """
        board_type = self.get_board_type(symbol)
        return self.PRICE_LIMITS.get(board_type, 0.10)

    def is_trading_time(self, check_time: datetime = None) -> bool:
        """
        判断是否为交易时间

        Args:
            check_time: 检查的时间点，默认为当前时间

        Returns:
            是否为交易时间
        """
        if check_time is None:
            check_time = datetime.now()

        # 周末
        if check_time.weekday() >= 5:
            return False

        # 节假日
        if check_time.strftime("%Y-%m-%d") in self.holidays:
            return False

        check_time_only = check_time.time()

        # 早盘
        if self.TRADING_HOURS["morning_start"] <= check_time_only <= self.TRADING_HOURS["morning_end"]:
            return True

        # 午盘
        if self.TRADING_HOURS["afternoon_start"] <= check_time_only <= self.TRADING_HOURS["afternoon_end"]:
            return True

        return False

    def is_call_auction_time(self, check_time: datetime = None) -> bool:
        """
        判断是否为集合竞价时间

        Args:
            check_time: 检查的时间点

        Returns:
            是否为集合竞价时间
        """
        if check_time is None:
            check_time = datetime.now()

        if check_time.weekday() >= 5:
            return False

        check_time_only = check_time.time()
        return self.CALL_AUCTION_HOURS["start"] <= check_time_only <= self.CALL_AUCTION_HOURS["end"]

    def get_market_status(self) -> Dict[str, Any]:
        """
        获取市场状态

        Returns:
            市场状态字典
        """
        now = datetime.now()
        is_trading = self.is_trading_time(now)
        is_call_auction = self.is_call_auction_time(now)

        if is_call_auction:
            status = "call_auction"
        elif is_trading:
            status = "trading"
        else:
            status = "closed"

        return {
            "status": status,
            "is_trading": is_trading,
            "is_call_auction": is_call_auction,
            "current_time": now.isoformat(),
            "next_open": self._get_next_open_time(now).isoformat(),
            "next_close": self._get_next_close_time(now).isoformat(),
        }

    def _get_next_open_time(self, check_time: datetime) -> datetime:
        """获取下一个开盘时间"""
        now = check_time

        # 如果是交易日的早盘前
        if now.weekday() < 5 and now.time() < self.TRADING_HOURS["morning_start"]:
            return now.replace(
                hour=self.TRADING_HOURS["morning_start"].hour,
                minute=self.TRADING_HOURS["morning_start"].minute,
                second=0,
                microsecond=0,
            )

        # 如果是交易日的午盘前
        if (
            now.weekday() < 5
            and self.TRADING_HOURS["morning_end"] <= now.time() < self.TRADING_HOURS["afternoon_start"]
        ):
            return now.replace(
                hour=self.TRADING_HOURS["afternoon_start"].hour,
                minute=self.TRADING_HOURS["afternoon_start"].minute,
                second=0,
                microsecond=0,
            )

        # 否则是下一个交易日
        return self._get_next_trading_day(now).replace(
            hour=self.TRADING_HOURS["morning_start"].hour,
            minute=self.TRADING_HOURS["morning_start"].minute,
            second=0,
            microsecond=0,
        )

    def _get_next_close_time(self, check_time: datetime) -> datetime:
        """获取下一个收盘时间"""
        now = check_time

        # 如果是交易日的午盘后
        if now.weekday() < 5 and now.time() >= self.TRADING_HOURS["afternoon_start"]:
            return now.replace(
                hour=self.TRADING_HOURS["afternoon_end"].hour,
                minute=self.TRADING_HOURS["afternoon_end"].minute,
                second=0,
                microsecond=0,
            )

        # 如果是交易日的早盘后
        if (
            now.weekday() < 5
            and self.TRADING_HOURS["morning_start"] <= now.time() <= self.TRADING_HOURS["morning_end"]
        ):
            return now.replace(
                hour=self.TRADING_HOURS["afternoon_end"].hour,
                minute=self.TRADING_HOURS["afternoon_end"].minute,
                second=0,
                microsecond=0,
            )

        # 如果是交易日但还没到午盘
        if (
            now.weekday() < 5
            and now.time() < self.TRADING_HOURS["afternoon_start"]
        ):
            return now.replace(
                hour=self.TRADING_HOURS["afternoon_end"].hour,
                minute=self.TRADING_HOURS["afternoon_end"].minute,
                second=0,
                microsecond=0,
            )

        # 否则是下一个交易日
        return self._get_next_trading_day(now).replace(
            hour=self.TRADING_HOURS["afternoon_end"].hour,
            minute=self.TRADING_HOURS["afternoon_end"].minute,
            second=0,
            microsecond=0,
        )

    def _get_next_trading_day(self, check_time: datetime) -> datetime:
        """获取下一个交易日"""
        current = check_time
        while True:
            current = current.replace(hour=0, minute=0, second=0, microsecond=0)
            current += timedelta(days=1)

            # 跳过周末
            if current.weekday() >= 5:
                continue

            # 跳过节假日
            if current.strftime("%Y-%m-%d") in self.holidays:
                continue

            return current

    def is_stock_suspended(self, symbol: str) -> bool:
        """
        判断股票是否停牌

        Args:
            symbol: 股票代码

        Returns:
            是否停牌
        """
        # TODO: 需要查询实际停牌信息
        return False

    def is_new_stock(self, symbol: str, list_date: str = None) -> bool:
        """
        判断是否为新股（上市未满 5 日）

        Args:
            symbol: 股票代码
            list_date: 上市日期 (YYYY-MM-DD)

        Returns:
            是否为新股
        """
        if list_date is None:
            # TODO: 查询上市日期
            return False

        list_dt = datetime.strptime(list_date, "%Y-%m-%d")
        days_since_listing = (datetime.now() - list_dt).days
        return days_since_listing <= 5

    def get_special_rules(self, symbol: str) -> Dict[str, Any]:
        """
        获取特殊规则

        Args:
            symbol: 股票代码

        Returns:
            特殊规则字典
        """
        # TODO: 查询新股、退市整理期等特殊股票
        return {
            "is_new_stock": self.is_new_stock(symbol),
            "is_delisting": False,
            "no_price_limit": False,  # 新股前 5 日无涨跌停
        }


# 导入 timedelta
from datetime import timedelta
