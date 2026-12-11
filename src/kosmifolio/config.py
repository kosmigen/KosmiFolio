import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./data/kosmifolio.db"
    openai_api_key: str = ""
    openai_model: str = ""

    @property
    def model_enabled(self) -> bool:
        return bool(self.openai_api_key and self.openai_model)

    @classmethod
    def from_environment(cls) -> "Settings":
        load_dotenv()
        return cls(
            database_url=os.getenv("KOSMIFOLIO_DATABASE_URL", cls.database_url),
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_model=os.getenv("OPENAI_MODEL", "").strip(),
        )
