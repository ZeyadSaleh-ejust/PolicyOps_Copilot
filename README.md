# PolicyOps Copilot

A command-line multi-agent assistant (AWS Strands Agents) that answers questions about internal
policies and operational records, with traceable sources.

- **Orchestrator Agent**: routes the question, combines evidence, writes the final answer.
- **Policy Agent**: searches policy documents (`data/policies/`) with `search_policies`.
- **Data Agent**: queries JSON records (`data/records/`) with `query_json`.

Every answer has three sections: **Answer**, **Reasoning**, **Sources**.

## Setup

_TODO_

## Usage

_TODO_

## Test Questions

Expected answers were written from the synthetic data **before** implementation.
"Actual output" is filled in from real runs (model: _TODO_).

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

### Actual outputs

_TODO: paste real CLI output for each question._

## Architecture

See [docs/architecture.md](docs/architecture.md).

## Technical Write-up

See [docs/writeup.md](docs/writeup.md).
