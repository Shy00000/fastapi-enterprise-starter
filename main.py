from fastapi import FastAPI
from routers import users
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from contextlib import asynccontextmanager

# 导入你的数据库引擎和 Base
from config.db_config import async_engine
from models.users import Base



# 1. 定义 lifespan（生命周期）函数
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- 服务启动时执行的代码 ----
    print("正在检查并创建数据库表...")
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ 数据库表创建完成！")

    yield  # 这里是分界线，yield 之前的代码在启动时运行，之后的在关闭时运行

    # ---- 服务关闭时执行的代码（如果需要清理资源可以写在这里）----
    print("服务正在关闭...")


# 2. 把 lifespan 传给 FastAPI 实例
app = FastAPI(lifespan=lifespan)

# 配置跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 根路由
@app.get("/")
async def root():
    return {"msg": "你好"}


# 注册用户路由
app.include_router(users.router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)