from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./data/knowledge_base.db"
    data_dir: Path = Path("data")
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "knowledgegraph"
    api_url: str = "http://localhost:8000"
    model_config = SettingsConfigDict(env_file=".env", env_prefix="KBG_", extra="ignore")


settings = Settings()
