"""Smoke test: Strands Agent talking to an Ollama server (e.g. one running in Colab)."""
import os
import sys

from strands import Agent
from strands.models.ollama import OllamaModel
from helpers.config import get_settings

# Set these in your shell; the host is the public tunnel URL printed by the Colab notebook
# (ngrok / cloudflared / etc.), or http://localhost:11434 for a local Ollama.
settings = get_settings()
HOST = settings.OLLAMA_MODEL_HOST
MODEL_ID = settings.OLLAMA_MODEL_ID


def main() -> None:
    print(f"Ollama host : {HOST}")
    print(f"Model       : {MODEL_ID}")
    model = OllamaModel(host=HOST, model_id=MODEL_ID)
    agent = Agent(model=model, system_prompt="Reply in one short sentence.")
    try:
        result = agent("what do you now about Python?")
    except Exception as exc:  # connection refused, tunnel down, model not pulled...
        print(f"\nLLM call failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
    print("\n--- final result ---")
    print(result)


if __name__ == "__main__":
    main()
