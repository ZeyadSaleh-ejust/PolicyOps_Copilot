"""Phase 0 check: can the configured model answer, and does it reliably call a tool?

Temporary script. Delete it once cli.py exists.

Usage:
    uv run python main.py                     # provider from .env (MODEL_PROVIDER)
    uv run python main.py --provider cohere --runs 5
"""

import argparse
import sys

from strands import Agent, tool

from policyops_copilot.config import get_settings
from policyops_copilot.llm import build_model

tool_calls = 0  # incremented by the tool itself: proof the model really called it


@tool
def add_numbers(a: int, b: int) -> int:
    """Add two integers and return the sum.

    Args:
        a: The first integer.
        b: The second integer.
    """
    global tool_calls
    tool_calls += 1
    return a + b


def run_check(runs: int) -> int:
    """Ask an addition question `runs` times; return how many runs used the tool and got 6912."""
    passed = 0
    for i in range(1, runs + 1):
        calls_before = tool_calls
        agent = Agent(  # fresh agent per run: no memory of earlier runs
            model=build_model(),
            system_prompt="For any arithmetic you MUST call the add_numbers tool. Never calculate yourself.",
            tools=[add_numbers],
            callback_handler=None,  # no streaming print; we print the result ourselves
        )
        answer = str(agent("What is 1234 + 5678?")).strip()
        used_tool = tool_calls > calls_before
        ok = used_tool and "6912" in answer.replace(",", "")
        passed += ok
        print(f"run {i}: tool_called={used_tool} correct={ok} | {answer[:80]!r}")
    return passed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--provider", choices=["ollama", "cohere"], help="override MODEL_PROVIDER")
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()

    settings = get_settings()
    if args.provider:
        settings.MODEL_PROVIDER = args.provider  # cached instance, so build_model() sees it
    model_id = settings.OLLAMA_MODEL_ID if settings.MODEL_PROVIDER == "ollama" else settings.COHERE_MODEL_ID
    print(f"provider={settings.MODEL_PROVIDER} model={model_id}", flush=True)

    try:
        passed = run_check(args.runs)
    except Exception as exc:  # tunnel down, bad key, rate limit, missing config...
        print(f"\nLLM call failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"\n{passed}/{args.runs} runs called the tool and answered correctly")
    sys.exit(0 if passed == args.runs else 2)


if __name__ == "__main__":
    main()
