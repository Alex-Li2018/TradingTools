"""
数据源连接性测试脚本
测试所有数据源适配器是否能正常连接和获取数据
"""

import sys
import os
from datetime import datetime, timedelta

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.environment.adapters import (
    TushareAdapter,
    BaostockAdapter,
    SinaAdapter,
    QQAdapter,
    CLSAdapter,
    EastMoneyAdapter,
    CnInfoAdapter,
    XueQiuAdapter,
    Century21Adapter,
)


colors = {
    "RESET": "\033[0m",
    "GREEN": "\033[92m",
    "RED": "\033[91m",
    "YELLOW": "\033[93m",
    "BLUE": "\033[94m",
}


def print_result(name, success, message=""):
    """打印测试结果"""
    status = f"{colors['GREEN']}✓ 成功{colors['RESET']}" if success else f"{colors['RED']}✗ 失败{colors['RESET']}"
    print(f"  [{status}] {name}")
    if message:
        print(f"         {message}")


def test_adapter(adapter, test_name, test_func):
    """测试适配器方法"""
    try:
        result = test_func()
        if result is None or result == False:
            print_result(test_name, False, "返回空值或 False")
            return False
        print_result(test_name, True, f"返回数据：{str(result)[:100]}..." if len(str(result)) > 100 else f"返回数据：{result}")
        return True
    except Exception as e:
        print_result(test_name, False, str(e))
        return False


def main():
    print("=" * 60)
    print("数据源连接性测试")
    print("=" * 60)
    print(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"测试股票：000001.SZ (平安银行)")
    print("=" * 60)

    test_symbol = "000001.SZ"
    results = {}

    # ==================== 1. Tushare ====================
    print("\n" + "-" * 60)
    print("1. Tushare Pro 测试")
    print("-" * 60)

    tushare_config = {"token": os.getenv("TUSHARE_TOKEN", "")}
    tushare = TushareAdapter(tushare_config)

    try:
        connected = tushare.connect()
        print_result("连接", connected)
        results["tushare"] = connected

        if connected:
            # 测试 K 线数据
            df = tushare.get_kline(test_symbol, "daily", datetime.now() - timedelta(days=30), datetime.now())
            print_result("K 线数据", not df.empty, f"获取到 {len(df)} 条数据" if not df.empty else "无数据")

            # 测试实时行情
            quote = tushare.get_realtime_quote(test_symbol)
            print_result("实时行情", bool(quote), str(quote)[:50] if quote else "无数据")
        else:
            print_result("K 线数据", False, "跳过（未连接）")
            print_result("实时行情", False, "跳过（未连接）")
    except Exception as e:
        print_result("Tushare 测试异常", False, str(e))
        results["tushare"] = False

    # ==================== 2. Baostock ====================
    print("\n" + "-" * 60)
    print("2. Baostock 测试")
    print("-" * 60)

    baostock = BaostockAdapter()

    try:
        connected = baostock.connect()
        print_result("连接", connected)
        results["baostock"] = connected

        if connected:
            df = baostock.get_kline(test_symbol, "daily", datetime.now() - timedelta(days=30), datetime.now())
            print_result("K 线数据", not df.empty, f"获取到 {len(df)} 条数据" if not df.empty else "无数据")
            baostock.disconnect()
        else:
            print_result("K 线数据", False, "跳过（未连接）")
    except Exception as e:
        print_result("Baostock 测试异常", False, str(e))
        results["baostock"] = False

    # ==================== 3. Sina ====================
    print("\n" + "-" * 60)
    print("3. Sina (新浪财经) 测试")
    print("-" * 60)

    sina = SinaAdapter()

    try:
        connected = sina.connect()
        print_result("连接", connected)
        results["sina"] = connected

        if connected:
            # 测试实时行情
            quote = sina.get_realtime_quote(test_symbol)
            print_result("实时行情", bool(quote), f"当前价：{quote.get('close', 'N/A')}" if quote else "无数据")

            # 测试 Level2
            level2 = sina.get_level2_quote(test_symbol)
            print_result("Level2 行情", bool(level2), f"买一：{level2.get('bid1', {})}" if level2 else "无数据")
        else:
            print_result("实时行情", False, "跳过（未连接）")
            print_result("Level2 行情", False, "跳过（未连接）")
    except Exception as e:
        print_result("Sina 测试异常", False, str(e))
        results["sina"] = False

    # ==================== 4. QQ (腾讯财经) ====================
    print("\n" + "-" * 60)
    print("4. QQ (腾讯财经) 测试")
    print("-" * 60)

    qq = QQAdapter()

    try:
        connected = qq.connect()
        print_result("连接", connected)
        results["qq"] = connected

        if connected:
            # 测试实时行情
            quote = qq.get_realtime_quote(test_symbol)
            print_result("实时行情", bool(quote), f"当前价：{quote.get('current', 'N/A')}" if quote else "无数据")

            # 测试 Level2
            level2 = qq.get_level2_quote(test_symbol)
            print_result("Level2 行情", bool(level2), f"买一：{level2.get('bid1', {})}" if level2 else "无数据")
        else:
            print_result("实时行情", False, "跳过（未连接）")
            print_result("Level2 行情", False, "跳过（未连接）")
    except Exception as e:
        print_result("QQ 测试异常", False, str(e))
        results["qq"] = False

    # ==================== 5. CLS (财联社) ====================
    print("\n" + "-" * 60)
    print("5. CLS (财联社) 测试")
    print("-" * 60)

    cls = CLSAdapter()

    try:
        connected = cls.connect()
        print_result("连接", connected)
        results["cls"] = connected

        if connected:
            # 测试电报快讯
            telegraph = cls.get_telegraph(limit=5)
            print_result("电报快讯", len(telegraph) > 0, f"获取到 {len(telegraph)} 条" if telegraph else "无数据")

            # 测试新闻
            news = cls.get_news(test_symbol, datetime.now() - timedelta(days=7), datetime.now())
            print_result("个股新闻", len(news) > 0, f"获取到 {len(news)} 条" if news else "无数据")
        else:
            print_result("电报快讯", False, "跳过（未连接）")
            print_result("个股新闻", False, "跳过（未连接）")
    except Exception as e:
        print_result("CLS 测试异常", False, str(e))
        results["cls"] = False

    # ==================== 6. EastMoney (东方财富) ====================
    print("\n" + "-" * 60)
    print("6. EastMoney (东方财富) 测试")
    print("-" * 60)

    eastmoney = EastMoneyAdapter()

    try:
        connected = eastmoney.connect()
        print_result("连接", connected)
        results["eastmoney"] = connected

        if connected:
            # 测试 K 线数据
            df = eastmoney.get_kline(test_symbol, "daily", datetime.now() - timedelta(days=30), datetime.now())
            print_result("K 线数据", not df.empty, f"获取到 {len(df)} 条数据" if not df.empty else "无数据")

            # 测试实时行情
            quote = eastmoney.get_realtime_quote(test_symbol)
            print_result("实时行情", bool(quote), str(quote)[:50] if quote else "无数据")

            # 测试资金流向
            flow = eastmoney.get_capital_flow(test_symbol, days=5)
            print_result("资金流向", bool(flow), f"主力净流入：{flow.get('summary', {}).get('total_main_force_net', 'N/A')}" if flow else "无数据")
        else:
            print_result("K 线数据", False, "跳过（未连接）")
            print_result("实时行情", False, "跳过（未连接）")
            print_result("资金流向", False, "跳过（未连接）")
    except Exception as e:
        print_result("EastMoney 测试异常", False, str(e))
        results["eastmoney"] = False

    # ==================== 7. CnInfo (巨潮资讯) ====================
    print("\n" + "-" * 60)
    print("7. CnInfo (巨潮资讯) 测试")
    print("-" * 60)

    cninfo = CnInfoAdapter()

    try:
        connected = cninfo.connect()
        print_result("连接", connected)
        results["cninfo"] = connected

        if connected:
            # 测试公告数据
            announcements = cninfo.get_news(test_symbol, datetime.now() - timedelta(days=30), datetime.now())
            print_result("公司公告", len(announcements) > 0, f"获取到 {len(announcements)} 条" if announcements else "无数据")
        else:
            print_result("公司公告", False, "跳过（未连接）")
    except Exception as e:
        print_result("CnInfo 测试异常", False, str(e))
        results["cninfo"] = False

    # ==================== 8. XueQiu (雪球) ====================
    print("\n" + "-" * 60)
    print("8. XueQiu (雪球) 测试")
    print("-" * 60)

    xueqiu = XueQiuAdapter()

    try:
        connected = xueqiu.connect()
        print_result("连接", connected)
        results["xueqiu"] = connected

        if connected:
            # 测试讨论数据
            discuss = xueqiu.get_stock_discuss(test_symbol, limit=5)
            print_result("个股讨论", len(discuss) > 0, f"获取到 {len(discuss)} 条" if discuss else "无数据")

            # 测试情绪指数
            sentiment = xueqiu.get_sentiment_index(test_symbol, days=7)
            print_result("情绪指数", bool(sentiment), f"情绪得分：{sentiment.get('sentiment_score', 'N/A')}" if sentiment else "无数据")
        else:
            print_result("个股讨论", False, "跳过（未连接）")
            print_result("情绪指数", False, "跳过（未连接）")
    except Exception as e:
        print_result("XueQiu 测试异常", False, str(e))
        results["xueqiu"] = False

    # ==================== 9. Century21 (21 世纪经济报道) ====================
    print("\n" + "-" * 60)
    print("9. Century21 (21 世纪经济报道) 测试")
    print("-" * 60)

    century21 = Century21Adapter()

    try:
        connected = century21.connect()
        print_result("连接", connected)
        results["21century"] = connected

        if connected:
            # 测试新闻数据
            news = century21.get_latest_news(limit=5)
            print_result("财经新闻", len(news) > 0, f"获取到 {len(news)} 条" if news else "无数据")
        else:
            print_result("财经新闻", False, "跳过（未连接）")
    except Exception as e:
        print_result("Century21 测试异常", False, str(e))
        results["21century"] = False

    # ==================== 测试结果汇总 ====================
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)

    success_count = sum(1 for v in results.values() if v)
    total_count = len(results)

    for name, success in results.items():
        status = f"{colors['GREEN']}✓{colors['RESET']}" if success else f"{colors['RED']}✗{colors['RESET']}"
        print(f"  {status} {name}")

    print("-" * 60)
    print(f"总计：{success_count}/{total_count} 数据源可用")

    if success_count == total_count:
        print(f"{colors['GREEN']}所有数据源连接正常！{colors['RESET']}")
    elif success_count > 0:
        print(f"{colors['YELLOW']}部分数据源不可用，请检查配置和网络连接{colors['RESET']}")
    else:
        print(f"{colors['RED']}所有数据源连接失败，请检查配置和网络连接{colors['RESET']}")

    print("=" * 60)

    return 0 if success_count == total_count else 1


if __name__ == "__main__":
    exit(main())
