from sqlalchemy.ext.asyncio import async_sessionmaker,AsyncSession,create_async_engine
from dotenv import load_dotenv
import os

#数据库URL
load_dotenv()
db_password = os.getenv("DB_PASSWORD")


ASYNC_DATABASE_URL = f"mysql+asyncmy://root:{db_password}@localhost:3306/my_backend?charset=utf8mb4"
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=True,
    pool_size=10,
    max_overflow=20
)


# 创建异步会话工厂

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False,
    class_=AsyncSession
)


#依赖项   用于获取数据库会话
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()



