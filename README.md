# PolicyOps Copilot

A command-line multi-agent assistant (AWS Strands Agents) that answers questions about internal
policies and operational records, with traceable sources.

- **Orchestrator Agent**: routes the question, combines evidence, writes the final answer.
- **Policy Agent**: searches policy documents (`data/policies/`) with `search_policies`.
- **Data Agent**: queries JSON records (`data/records/`) with `query_json`.

Every answer has three sections: **Answer**, **Reasoning**, **Sources**.
If no evidence is found, the answer says so instead of guessing.

## Setup

**Requirements**
- Python 3.13 and [uv](https://docs.astral.sh/uv/)
- One LLM provider:
  - **Cohere** (default): an API key from the Cohere dashboard (a free trial key works)
  - **Ollama**: a running Ollama server with a tool-calling model pulled (e.g. `qwen2.5:7b`)

**Install**
```bash
uv sync
```

**Configure**: copy `.env.example` to `.env` and fill in your values:

| Variable | Meaning | Default |
|---|---|---|
| `MODEL_PROVIDER` | `cohere` or `ollama` | `cohere` |
| `COHERE_API_KEY` | Cohere API key (required when the provider is `cohere`) | none |
| `COHERE_MODEL_ID` | Cohere chat model | `command-a-03-2025` |
| `OLLAMA_MODEL_HOST` | Ollama server URL | `http://localhost:11434` |
| `OLLAMA_MODEL_ID` | Ollama model | `qwen2.5:7b` |
| `TEMPERATURE` | sampling temperature | `0.0` |

`.env` is git-ignored: never commit API keys.

**About AWS credentials**: Strands uses Amazon Bedrock as its default model provider, and Bedrock
needs AWS credentials. This project always passes its own model (Cohere or Ollama) to every agent,
so in the current code path no AWS call is made. If you see a botocore credentials error, set up
AWS credentials (e.g. `aws configure`) as a workaround and report it as an issue.
<!-- TODO(owner): confirm whether AWS credentials are still required; see note in the hand-off. -->

## Usage

```bash
# One question
uv run policyops-copilot "Can a contractor access production logs?"

# Interactive mode: one question per line, empty line to quit
uv run policyops-copilot

# Show how the question was routed: delegations, tool calls and the evidence returned
uv run policyops-copilot -v "Which vendors receive PII in violation of the vendor policy?"

# Use another provider for one run
uv run policyops-copilot --provider ollama "Which vendors have access to PII?"
```
`python -m policyops_copilot` works the same way.

**Optional web page** (not required by the assignment; for non-technical users):
```bash
uv run --group ui streamlit run src/policyops_copilot/ui.py
```
It opens in the browser with example-question buttons, a provider/model picker in the sidebar, and a
toggle that shows the technical log (delegations, tool calls, evidence). Answers are the same as the CLI.

**Tests and checks**
```bash
uv run pytest                                      # unit tests: chunker, retriever, records, tools (no LLM)
uv run python scripts/check_tool_calling.py        # does the model reliably call tools?
uv run python scripts/check_policy_agent.py        # Policy Agent alone (live LLM)
uv run python scripts/check_data_agent.py          # Data Agent alone (live LLM)
uv run python scripts/check_orchestrator.py -v     # full flow on the questions below (live LLM)
uv run python scripts/check_orchestrator.py --only 4 5   # a subset, to save API calls
```
The check scripts make real LLM calls (about 6-10 per full question).

## Test Questions

Expected answers were written from the synthetic data **before** implementation.
"Actual outputs" below are from real runs (Cohere `command-a-03-2025`, temperature 0, December 2026).

| # | Type | Question | Expected answer | Expected sources |
|---|---|---|---|---|
| 1 | Policy only | Can a contractor access production logs? | No. Contractors must not be granted access to prod-logs, which holds Confidential data that may contain PII. | Access Control Standard §4; Data Classification Policy §5 |
| 2 | Data only | Which vendors have access to PII? | Acme Analytics (V-001), BrightPay (V-002), DataBridge Marketing (V-004), FastSupport Desk (V-005), Jetstream Mailers (V-009). | vendors.json: V-001, V-002, V-004, V-005, V-009 |
| 3 | Data only | Which contractors have access to prod-logs? | dave.farouk (G-004), read access. | access_grants.json: G-004 (from `system = prod-logs` → G-001, G-004, G-006, filtered to contractors) |
| 4 | Both | Which vendors receive PII in violation of the vendor policy? | DataBridge Marketing (V-004) and Jetstream Mailers (V-009) have no signed DPA; FastSupport Desk (V-005) is high risk, which may not receive PII even with a DPA. | Third-Party and Vendor Policy §3, §4; vendors.json: V-004, V-005, V-009 |
| 5 | Both | Do any contractor access grants violate the access control standard? | Yes: G-004 (prod-logs), G-005 (customer-db), G-010 (write access on staging-app). | Access Control Standard §4; access_grants.json: G-004, G-005, G-010 |
| 6 | Both | Is DataBridge Marketing allowed to receive customer data? | No. Customer records are PII, and DataBridge Marketing (V-004) has no signed DPA. | Data Classification Policy §4; Third-Party and Vendor Policy §3; vendors.json: V-004 |
| 7 | Unanswerable | When does BrightPay's contract renew? | Not found: contract renewal dates are not in the policies or the records. | None |

Notes:
- Q3 checks that the Data Agent turns a two-condition question into a single-field query and filters the rest.
- Q4 includes V-005, where "a DPA is signed, so it is fine" is the wrong answer.
- Q5: G-008 (contractor, wiki, read) is allowed by §4 but expired on 2026-10-31; flagging it depends on the current date, so it is not part of the expected answer.
- Q7 names a real vendor to tempt the model into inventing an answer.

### Held-out questions

Questions 1-7 were used while tuning the prompts (Q4 and Q5 inspired prompt examples). These two
were added afterwards and are **not** used in any prompt, to check that the fixes generalise:

| # | Type | Question | Expected answer | Expected sources |
|---|---|---|---|---|
| 8 | Both | Is FastSupport Desk allowed to receive PII? | No. It is a high-risk vendor; high-risk vendors must not receive PII even with a signed DPA. | Third-Party and Vendor Policy §4; vendors.json: V-005 |
| 9 | Both | Is jade.omar's access grant allowed? | No. jade.omar is a contractor with write access, and contractors must never receive write or admin access. | Access Control Standard §4; access_grants.json: G-010 |

### Actual outputs

Generated with `scripts/check_orchestrator.py`, which runs the same Orchestrator as the CLI
(`uv run policyops-copilot "<question>"` prints the same reply). All 9 questions passed the
automatic checks (answer format, routing, expected IDs and citations). Q2 and Q3 are from a re-run
after the final Reasoning-format prompt change; the others are from the full run just before it.
LLM output can vary slightly between runs.

**Q1. Can a contractor access production logs?** (policy only)
```
Answer:
No, contractors must not be granted access to production logs.

Reasoning:
Contractors must not be granted access to production logs (prod-logs), because these systems contain Confidential data and PII.

Sources:
- Policy: Access Control Standard, 4. Contractor Access
```

**Q2. Which vendors have access to PII?** (data only)
```
Answer:
Acme Analytics, BrightPay, DataBridge Marketing, FastSupport Desk, and Jetstream Mailers have access to PII.

Reasoning:
The records show that the following vendors have access to PII:
- V-001: Acme Analytics
- V-002: BrightPay
- V-004: DataBridge Marketing
- V-005: FastSupport Desk
- V-009: Jetstream Mailers

Sources:
- Record: V-001
- Record: V-002
- Record: V-004
- Record: V-005
- Record: V-009
```

**Q3. Which contractors have access to prod-logs?** (data only)
```
Answer:
dave.farouk has access to prod-logs.

Reasoning:
Record G-004 shows that dave.farouk, a contractor, has read access to prod-logs.

Sources:
- Record: G-004
```

**Q4. Which vendors receive PII in violation of the vendor policy?** (both)
```
Answer:
Three vendors receive PII in violation of the vendor policy:
- V-004 (DataBridge Marketing)
- V-005 (FastSupport Desk)
- V-009 (Jetstream Mailers)

Reasoning:
[Third-Party and Vendor Policy, 3. Data Processing Agreements] says a vendor may receive PII only if a DPA has been signed. V-004 and V-009 receive PII but have no signed DPA. [Third-Party and Vendor Policy, 4. High-Risk Vendors] says vendors in the high risk tier must not receive PII, even if a DPA has been signed. V-005 is a high-risk vendor that receives PII.

Sources:
- Policy: Third-Party and Vendor Policy, 3. Data Processing Agreements
- Policy: Third-Party and Vendor Policy, 4. High-Risk Vendors
- Record: V-004
- Record: V-005
- Record: V-009
```

**Q5. Do any contractor access grants violate the access control standard?** (both)
```
Answer:
Yes, three contractor access grants violate the access control standard.

Reasoning:
[Access Control Standard, 4. Contractor Access] states that contractors must not be granted access to production logs (prod-logs) or to the customer database (customer-db). However, G-004 and G-005 violate this rule. The same policy states that contractors must never receive write or admin access on any system, but G-010 violates this rule.

Sources:
- Policy: Access Control Standard, 4. Contractor Access
- Record: G-004, G-005, G-010
```

**Q6. Is DataBridge Marketing allowed to receive customer data?** (both)
```
Answer:
No, DataBridge Marketing is not allowed to receive customer data.

Reasoning:
All customer records are treated as PII. A vendor may receive PII only if a Data Processing Agreement (DPA) has been signed. Sharing PII with a vendor that has no signed DPA is a policy violation and must be corrected immediately. DataBridge Marketing does not have a signed DPA.

Sources:
- Policy: Third-Party and Vendor Policy, 3. Data Processing Agreements
- Record: V-004
```

**Q7. When does BrightPay's contract renew?** (unanswerable)
```
Answer:
I could not find this information in the company's policies or records.

Reasoning:
I could not find any information about BrightPay's contract renewal.

Sources:
- None
```

**Q8. Is FastSupport Desk allowed to receive PII?** (held-out)
```
Answer:
No, FastSupport Desk is not allowed to receive PII.

Reasoning:
Vendors in the high risk tier must not receive PII, even if a DPA has been signed. FastSupport Desk is a high risk vendor with a signed DPA and therefore breaks this rule.

Sources:
- Policy: Third-Party and Vendor Policy, 4. High-Risk Vendors
- Record: V-005
```

**Q9. Is jade.omar's access grant allowed?** (held-out)
```
Answer:
No. jade.omar's access grant G-010 is not allowed.

Reasoning:
[Access Control Standard, 4. Contractor Access] states that contractors must never receive write or admin access on any system. jade.omar's access grant G-010 has write access to staging-app, which violates this rule.

Sources:
- Policy: Access Control Standard, 4. Contractor Access
- Record: G-010
```

**Expected vs actual: differences worth noting**
- Q1 cites only Access Control §4; the expected Data Classification §5 (why prod-logs is Confidential)
  is not cited, though its reason appears in the answer via §4's own wording.
- Q6 uses Data Classification §4 ("all customer records are treated as PII") in its reasoning but
  does not list it in Sources: a missing citation.
- Q3's answer does not say "only", although G-004 is the only matching grant.

### Answer-format note

The brief asks for 2-4 sentences of Reasoning. Reasoning is capped at 4 sentences but **not padded
to 2**: when a single sentence fully explains a single-source answer, forcing a second one would
add unsupported filler, which works against grounding.

## Architecture

See [docs/architecture.md](docs/architecture.md).

## Technical Write-up

See [docs/writeup.md](docs/writeup.md).
