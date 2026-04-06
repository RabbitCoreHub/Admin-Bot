from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List


class Settings(BaseSettings):
    BOT_TOKEN: str
    ADMIN_IDS: List[int] = []
    DB_PATH: str = "support.db"

    # Anti-flood settings
    FLOOD_MAX_MESSAGES: int = 2       # max messages allowed in window
    FLOOD_WINDOW_SECONDS: int = 3     # time window in seconds
    FLOOD_WARN_THRESHOLD: int = 5     # messages before warning is sent

    @field_validator("ADMIN_IDS", mode="before")
    @classmethod
    def parse_admin_ids(cls, v):
        if isinstance(v, str):
            return [int(i.strip()) for i in v.split(",") if i.strip()]
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
