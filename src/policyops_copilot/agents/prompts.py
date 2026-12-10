"""System prompts for the three agents, kept separate from wiring code.

- ORCHESTRATOR: classify (policy / data / both / none), delegate, merge, and answer
  in Answer / Reasoning / Sources format; cite only IDs returned by specialists.
- POLICY_AGENT: always call search_policies first; cite "doc §section";
  reply exactly "NO RELEVANT POLICY FOUND" when there is no evidence.
- DATA_AGENT: map the question to (dataset, field, value); list valid datasets/fields;
  always include record IDs; reply exactly "NO MATCHING RECORDS" when empty.
"""
