"""Live check for the Data Agent (uses real LLM calls: about 2-4 per question).

For each question: did the agent call query_json, and does the answer cite exactly the
expected record IDs (no missing ones, no invented or extra ones), or the "not found" line?

Usage:
    uv run python scripts/check_data_agent.py                    # provider from .env
    uv run python scripts/check_data_agent.py --provider ollama
"""

import argparse
import re
import sys

from policyops_copilot.agents.data_agent import build_data_agent
from policyops_copilot.agents.prompts import NO_RECORDS_FOUND
from policyops_copilot.agents.trace import tool_calls
from policyops_copilot.config import get_settings

RECORD_ID = re.compile(r"\b[VG]-\d{3}\b")  # vendor_id / grant_id format

# (question, exact set of IDs the answer must cite; None = must reply NO_RECORDS_FOUND)
CASES = [
    ("Which vendors have access to PII?", {"V-001", "V-002", "V-004", "V-005", "V-009"}),
    ("Which contractors have access to prod-logs?", {"G-004"}),  # needs a second, manual filter
    ("When does BrightPay's contract renew?", None),  # field does not exist
]


def check(answer: str, expected_ids: set[str] | None) -> bool:
    if expected_ids is None:
        return NO_RECORDS_FOUND in answer
    return set(RECORD_ID.findall(answer)) == expected_ids


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["ollama", "cohere"], help="override MODEL_PROVIDER")
    args = parser.parse_args()
    if args.provider:
        get_settings().MODEL_PROVIDER = args.provider
    print(f"provider={get_settings().MODEL_PROVIDER}\n", flush=True)

    passed = 0
    for question, expected_ids in CASES:
        agent = build_data_agent()
        try:
            answer = str(agent(question)).strip()
        except Exception as exc:  # tunnel down, bad key, rate limit...
            print(f"LLM call failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            sys.exit(1)

        calls = tool_calls(agent)
        ok = bool(calls) and check(answer, expected_ids)
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {question}")
        print(f"      expected: {sorted(expected_ids) if expected_ids else NO_RECORDS_FOUND}")
        for name, tool_input in calls:
            print(f"      tool: {name}({tool_input})")
        print("      " + answer.replace("\n", "\n      ") + "\n", flush=True)

    print(f"{passed}/{len(CASES)} passed")
    sys.exit(0 if passed == len(CASES) else 2)


if __name__ == "__main__":
    main()
