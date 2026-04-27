from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "sqlite+aiosqlite:///./data/paragraphs.db"
    metaphorpsum_base_url: str = "http://metaphorpsum.com"
    dictionary_base_url: str = "https://api.dictionaryapi.dev/api/v2/entries/en"
    http_timeout: float = 10.0
    http_retries: int = 2


settings = Settings()
