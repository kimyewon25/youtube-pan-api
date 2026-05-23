from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    youtube_api_key: str = ""
    max_comments: int = 200
    sentiment_batch_size: int = 16

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()