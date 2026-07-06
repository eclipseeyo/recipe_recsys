from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DB_HOST: str
    DB_PORT: int
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str

    OPENROUTER_API_KEY: str
    OPENROUTER_MODEL: str = "openai/gpt-oss-120b:free"

    VK_GROUP_TOKEN: str
    VK_GROUP_ID: int
    API_BASE_URL: str = "http://127.0.0.1:8000"

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+psycopg2://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    class Config:
        env_file = ".env"


settings = Settings()