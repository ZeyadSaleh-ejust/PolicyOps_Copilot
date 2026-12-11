"""Command-line interface for PolicyOps Copilot.

    policyops-copilot "Can a contractor access production logs?"    # one question
    policyops-copilot                                               # interactive: one question per line
    policyops-copilot -v "..."                                      # also log delegations and tool calls
    policyops-copilot --provider ollama "..."                       # override MODEL_PROVIDER from .env

Answers go to stdout; logs and errors go to stderr.
"""

import argparse
import logging
import sys

from policyops_copilot.agents.orchestrator import build_orchestrator
from policyops_copilot.config import get_settings
from policyops_copilot.llm import ModelConfigError


def ask(question: str) -> str:
    """Answer one question with a new Orchestrator, so no history carries over between questions."""
    return str(build_orchestrator()(question)).strip()


def setup_logging(verbose: bool) -> None:
    """INFO shows each delegation, tool call and specialist answer; WARNING shows only problems."""
    logging.basicConfig(level=logging.INFO if verbose else logging.WARNING, format="  [%(name)s] %(message)s")
    for noisy in ("strands", "httpx", "httpx2"):  # library internals and per-request HTTP logs
        logging.getLogger(noisy).setLevel(logging.WARNING)


def answer_and_print(question: str) -> bool:
    """Print the answer to one question; on a model/API failure print a one-line error. Returns success."""
    try:
        print(ask(question), flush=True)
        return True
    except ModelConfigError as exc:  # e.g. missing API key: retrying will not help
        raise SystemExit(f"Configuration error: {exc}") from exc
    except Exception as exc:  # tunnel down, bad key, rate limit, network...
        print(f"Model call failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="policyops-copilot", description="Ask questions about company policies and records.")
    parser.add_argument("question", nargs="*", help="the question; omit it for interactive mode")
    parser.add_argument("--provider", choices=["ollama", "cohere"], help="override MODEL_PROVIDER from .env")
    parser.add_argument("-v", "--verbose", action="store_true", help="log delegations, tool calls and evidence")
    args = parser.parse_args(argv)

    setup_logging(args.verbose)
    settings = get_settings()
    if args.provider:
        settings.MODEL_PROVIDER = args.provider  # cached settings: build_model() sees the override

    if args.question:  # one-shot mode
        return 0 if answer_and_print(" ".join(args.question)) else 1

    print(f"PolicyOps Copilot ({settings.MODEL_PROVIDER}). Ask a question, or press Enter to quit.")
    while True:
        try:
            question = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not question:
            return 0
        print()
        answer_and_print(question)


if __name__ == "__main__":
    sys.exit(main())
