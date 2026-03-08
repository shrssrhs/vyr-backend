from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    debug: bool = False
    secret_key: str = "change-me-in-production-use-openssl-rand-hex-32"
    admin_username: str = "admin"
    admin_password: str = "admin123"
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    frontend_url: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()