"""Orchestrator Agent (Agents as Tools pattern).

Plan:
- @tool ask_policy_agent(question) and @tool ask_data_agent(question): each builds a fresh
  specialist, calls it, logs the delegation, and returns its text (or an error string).
- A builder that returns the Orchestrator Agent with the ORCHESTRATOR prompt and only
  those two tools (no direct access to search_policies / query_json).
"""
