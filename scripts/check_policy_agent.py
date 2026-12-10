"""Live check for the Policy Agent (uses real LLM calls: about 2-4 per question).

For each question: did the agent call search_policies, and does the answer contain the
expected citation (or the exact "not found" line)?

Usage:
    uv run python scripts/check_policy_agent.py                    # provider from .env
    uv run python scripts/check_policy_agent.py --provider ollama
"""

import argparse
import sys

from policyops_copilot.agents.policy_agent import build_policy_agent
from policyops_copilot.agents.prompts import NO_POLICY_FOUND
from policyops_copilot.agents.trace import tool_calls
from policyops_copilot.config import get_settings

# (question, text the answer must contain)
CASES = [
    ("Can a contractor access production logs?", "Contractor Access"),
    ("Do vendors that receive PII need a signed DPA?", "Data Processing Agreements"),
    ("What is the parental leave policy?", NO_POLICY_FOUND),
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["ollama", "cohere"], help="override MODEL_PROVIDER")
    args = parser.parse_args()
    if args.provider:
        get_settings().MODEL_PROVIDER = args.provider
    print(f"provider={get_settings().MODEL_PROVIDER}\n", flush=True)

    passed = 0
    for question, expected in CASES:
        agent = build_policy_agent()
        try:
            answer = str(agent(question)).strip()
        except Exception as exc:  # tunnel down, bad key, rate limit...
            print(f"LLM call failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            sys.exit(1)

        calls = tool_calls(agent)
        ok = bool(calls) and expected in answer
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {question}")
        for name, tool_input in calls:
            print(f"      tool: {name}({tool_input})")
        print("      " + answer.replace("\n", "\n      ") + "\n", flush=True)

    print(f"{passed}/{len(CASES)} passed")
    sys.exit(0 if passed == len(CASES) else 2)


if __name__ == "__main__":
    main()
