"""
TradingAgent 主入口
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes.stock import stock_router


def create_app() -> FastAPI:
    """创建 FastAPI 应用"""

    app = FastAPI(
        title="TradingAgent API",
        description="A 股股票咨询 Agent 系统 - 企业级交易辅助决策平台",
        version="0.1.0",
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    app.include_router(stock_router)

    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}

    @app.get("/")
    async def root():
        return {
            "name": "TradingAgent API",
            "version": "0.1.0",
            "docs": "/docs",
        }

    return app
