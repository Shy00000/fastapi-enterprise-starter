import json
from config.cache_conf import redis_client

# 1. 存缓存 (带过期时间，比如60秒)
async def set_cache(key, data, expire=60):
    await redis_client.setex(key, expire, json.dumps(data, ensure_ascii=False))

# 2. 取缓存
async def get_cache(key):
    data = await redis_client.get(key)
    return json.loads(data) if data else None

# 3. 删缓存 (数据更新时用)
async def delete_cache(key):
    await redis_client.delete(key)