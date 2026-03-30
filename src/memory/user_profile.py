"""
User Profile Manager - 用户画像管理
"""

from typing import Dict, Any, Optional
from datetime import datetime


class UserProfileManager:
    """用户画像管理器"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.profiles: Dict[str, Dict] = {}

    def get_profile(self, user_id: str) -> Optional[Dict]:
        """获取用户画像"""
        return self.profiles.get(user_id)

    def update_profile(self, user_id: str, profile: Dict) -> bool:
        """更新用户画像"""
        self.profiles[user_id] = {
            "user_id": user_id,
            "risk_profile": profile.get("risk_profile", "balanced"),
            "investment_horizon": profile.get("investment_horizon", "medium"),
            "preferred_industries": profile.get("preferred_industries", []),
            "watchlist": profile.get("watchlist", []),
            "portfolio": profile.get("portfolio", {}),
            "notification_preferences": profile.get("notification_preferences", {}),
            "updated_at": datetime.now().isoformat(),
        }
        return True

    def add_to_watchlist(self, user_id: str, symbol: str) -> bool:
        """添加关注股票"""
        if user_id not in self.profiles:
            return False

        if symbol not in self.profiles[user_id].get("watchlist", []):
            self.profiles[user_id]["watchlist"].append(symbol)
            return True
        return False

    def remove_from_watchlist(self, user_id: str, symbol: str) -> bool:
        """移除关注股票"""
        if user_id not in self.profiles:
            return False

        watchlist = self.profiles[user_id].get("watchlist", [])
        if symbol in watchlist:
            watchlist.remove(symbol)
            return True
        return False

    def get_risk_profile(self, user_id: str) -> str:
        """获取用户风险偏好"""
        profile = self.get_profile(user_id)
        if profile:
            return profile.get("risk_profile", "balanced")
        return "balanced"
