from fastapi import FastAPI
from routers import users, AI_router
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from contextlib import asynccontextmanager
from news_cache import set_cache, get_cache, delete_cache
from config.cache_conf import redis_client
from config.db_config import async_engine
from models.users import Base

app = FastAPI()

# 1. 定义 lifespan（生命周期）函数
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- 服务启动时执行的代码 ----
    print("正在检查并创建数据库表...")
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ 数据库表创建完成！")

    try:
        yield
    finally:
        # ---- 服务关闭时释放连接池 ----
        print("服务正在关闭...")
        await AI_router.close_client()
        await async_engine.dispose()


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
    return {"msg": "Hello World"}




@app.get("/test-cache")
async def test_cache():
    cached = get_cache("test_key")
    if cached:
        return {"msg": "来自 Redis 缓存", "data": cached}

    fake_data = {"id": 1, "title": "新闻标题"}
    set_cache("test_key", fake_data, expire=10)
    return {"msg": "来自 MySQL，已存入缓存", "data": fake_data}


@app.get("/test-redis")
async def test_redis():
    await redis_client.set("test_key", "hello")
    val = await redis_client.get("test_key")
    return {"value": val}


# 注册路由
app.include_router(users.router)
app.include_router(AI_router.router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)