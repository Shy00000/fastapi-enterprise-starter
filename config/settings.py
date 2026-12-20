from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DB_PASSWORD: str
    DB_HOST: str
    DASHSCOPE_API_KEY: str
    REDIS_URL: str

    # 拼接成 SQLAlchemy 需要的完整格式
    @property
    def DATABASE_URL(self):
        return f"mysql+aiomysql://root:{self.DB_PASSWORD}@{self.DB_HOST}:3306/my_backend"

    class Config:
        env_file = ".env"

settings = Settings()