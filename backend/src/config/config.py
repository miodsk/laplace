from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DEEPSEEK_API_KEY: str
    POSTGRES_URL: str
    BOCHA_API_KEY: str
    ASYNC_POSTGRES_URL: str
    ZHIPU_API_KEY: str
    DASHSCOPE_API_KEY: str
    NEO4J_URI: str
    WORK_DIR: str
    ELASTICSEARCH_URL: str = "http://localhost:9201"
    langsmith_tracing: bool = False
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_api_key: Optional[str] = None
    langsmith_project: Optional[str] = None

    # 指定 .env 文件路径，默认会读取项目根目录的 .env
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
