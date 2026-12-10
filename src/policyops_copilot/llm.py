"""Model factory: the only module that knows about LLM providers.

Every agent gets its model from build_model(), so switching provider is a .env change only.
"""

from strands.models import Model

from policyops_copilot.config import Settings, get_settings

# Cohere is reached through its OpenAI-compatible endpoint (per the Strands Cohere docs);
# Strands has no separate Cohere provider class.
COHERE_BASE_URL = "https://api.cohere.ai/compatibility/v1"


class ModelConfigError(RuntimeError):
    """Raised when the selected provider is missing required configuration."""


def build_model(settings: Settings | None = None) -> Model:
    """Build the Strands model selected by settings.MODEL_PROVIDER."""
    settings = settings or get_settings()

    if settings.MODEL_PROVIDER == "ollama":
        from strands.models.ollama import OllamaModel

        return OllamaModel(
            host=settings.OLLAMA_MODEL_HOST,
            model_id=settings.OLLAMA_MODEL_ID,
            temperature=settings.TEMPERATURE,
        )

    if settings.MODEL_PROVIDER == "cohere":
        if settings.COHERE_API_KEY is None:
            raise ModelConfigError("MODEL_PROVIDER=cohere but COHERE_API_KEY is not set in .env")
        from strands.models.openai import OpenAIModel

        return OpenAIModel(
            client_args={
                "api_key": settings.COHERE_API_KEY.get_secret_value(),
                "base_url": COHERE_BASE_URL,
            },
            model_id=settings.COHERE_MODEL_ID,
            # The Cohere compatibility API rejects stream_options, so unset the SDK default.
            params={"temperature": settings.TEMPERATURE, "stream_options": None},
        )

    raise ModelConfigError(f"Unknown MODEL_PROVIDER: {settings.MODEL_PROVIDER!r}")
