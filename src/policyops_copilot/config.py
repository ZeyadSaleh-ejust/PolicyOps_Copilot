"""Application settings loaded from .env (migrate src/helpers/config.py here).

Plan:
- Pydantic v2 style (SettingsConfigDict), absolute path to the project's .env.
- Fields: MODEL_PROVIDER, OLLAMA_MODEL_HOST, OLLAMA_MODEL_ID, fallback provider key/model.
- Paths to data/policies and data/records.
- Cached accessor so .env is read once.
"""
