"""Model factory: the only module that knows about LLM providers.

Plan: build_model(settings) returns a Strands model (OllamaModel, AnthropicModel, ...)
chosen by settings.MODEL_PROVIDER. Switching providers is then a .env change only.
"""
