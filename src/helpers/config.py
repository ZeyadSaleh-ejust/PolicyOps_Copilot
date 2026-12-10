from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

class Settings(BaseSettings):
    OLLAMA_MODEL_ID: str
    OLLAMA_MODEL_HOST: str
    COHERE_API_KEY: str
    

    class Config:
        env_file = ".env"
        

def get_settings() -> Settings:
    return Settings()