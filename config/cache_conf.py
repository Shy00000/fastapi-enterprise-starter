import redis.asyncio as redis


REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0



#创建redis的连接对象
redis_client = redis.Redis(
    host=REDIS_HOST,         #redis 服务器的主机地址
    port=REDIS_PORT,         #redis 端口号
    db=REDIS_DB,             #redis 数据库编号,0~15
    decode_responses=True    # 是否将字节数据解码为字符串
)
