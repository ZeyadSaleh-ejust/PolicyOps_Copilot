"""Live check for the full multi-agent flow on the README test questions.

Costs about 6-8 LLM calls per question. Use --only to run a subset.

Checks per question:
- format: the reply has the Answer / Reasoning / Sources headings, in that order
- routing: the Orchestrator called the expected specialist(s)
- evidence: every expected record ID / text appears in the reply

Usage:
    uv run python scripts/check_orchestrator.py                  # all questions
    uv run python scripts/check_orchestrator.py --only 4 7       # just questions 4 and 7
    uv run python scripts/check_orchestrator.py --provider ollama -v   # -v: show delegation logs
"""

import argparse
import logging
import re
import sys

from policyops_copilot.agents.orchestrator import build_orchestrator
from policyops_copilot.agents.prompts import NOT_FOUND_ANSWER
from policyops_copilot.agents.trace import tool_calls
from policyops_copilot.config import get_settings

POLICY, DATA = "ask_policy_agent", "ask_data_agent"
RECORD_ID = re.compile(r"\b[VG]-\d{3}\b")
FORMAT = re.compile(r"Answer:.*Reasoning:.*Sources:", re.DOTALL)

# Same questions as the README. (question, expected specialists or None = any, required IDs, required text)
CASES = {
    1: ("Can a contractor access production logs?", {POLICY}, set(), "Contractor Access"),
    2: ("Which vendors have access to PII?", {DATA}, {"V-001", "V-002", "V-004", "V-005", "V-009"}, None),
    3: ("Which contractors have access to prod-logs?", {DATA}, {"G-004"}, "dave.farouk"),  # name copied exactly
    4: ("Which vendors receive PII in violation of the vendor policy?", {POLICY, DATA}, {"V-004", "V-005", "V-009"}, None),
    5: ("Do any contractor access grants violate the access control standard?", {POLICY, DATA}, {"G-004", "G-005", "G-010"}, None),
    6: ("Is DataBridge Marketing allowed to receive customer data?", {POLICY, DATA}, {"V-004"}, None),
    7: ("When does BrightPay's contract renew?", None, set(), NOT_FOUND_ANSWER),
    # Held-out cases (README "Held-out questions"): never used as prompt examples, so they test
    # whether the prompt fixes generalise.
    8: ("Is FastSupport Desk allowed to receive PII?", {POLICY, DATA}, {"V-005"}, "High-Risk Vendors"),
    9: ("Is jade.omar's access grant allowed?", {POLICY, DATA}, {"G-010"}, "Contractor Access"),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["ollama", "cohere"], help="override MODEL_PROVIDER")
    parser.add_argument("--only", type=int, nargs="+", choices=sorted(CASES), help="question numbers to run")
    parser.add_argument("-v", "--verbose", action="store_true", help="log delegations and specialist tool calls")
    args = parser.parse_args()

    if args.verbose:
        logging.basicConfig(level=logging.INFO, format="  [%(name)s] %(message)s")
        logging.getLogger("strands").setLevel(logging.WARNING)  # keep only our own logs
        logging.getLogger("httpx2").setLevel(logging.WARNING)
    if args.provider:
        get_settings().MODEL_PROVIDER = args.provider
    print(f"provider={get_settings().MODEL_PROVIDER}\n", flush=True)

    numbers = args.only or sorted(CASES)
    passed = 0
    for n in numbers:
        question, route, ids, text = CASES[n]
        print(f"Q{n}: {question}", flush=True)
        agent = build_orchestrator()
        try:
            reply = str(agent(question)).strip()
        except Exception as exc:
            print(f"LLM call failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            sys.exit(1)

        called = {name for name, _ in tool_calls(agent)}
        problems = []
        if not FORMAT.search(reply):
            problems.append("missing Answer/Reasoning/Sources format")
        if route is not None and called != route:
            problems.append(f"routing: called {sorted(called) or 'nothing'}, expected {sorted(route)}")
        if missing := ids - set(RECORD_ID.findall(reply)):
            problems.append(f"missing IDs {sorted(missing)}")
        if text and text not in reply:
            problems.append(f"missing text {text!r}")
        if "N/A" in reply:
            problems.append("contains N/A (empty Reasoning or Sources)")

        passed += not problems
        print("PASS" if not problems else "FAIL: " + "; ".join(problems))
        print("  " + reply.replace("\n", "\n  ") + "\n", flush=True)

    print(f"{passed}/{len(numbers)} passed")
    sys.exit(0 if passed == len(numbers) else 2)


if __name__ == "__main__":
    main()
