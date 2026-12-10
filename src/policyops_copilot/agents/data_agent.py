"""Builder for the Data Agent: an LLM that can only query the JSON records."""

from strands import Agent

from policyops_copilot.agents.prompts import DATA_AGENT_PROMPT
from policyops_copilot.llm import build_model
from policyops_copilot.tools.data_tools import query_json


def build_data_agent() -> Agent:
    """Return a new Data Agent (empty conversation history, so questions never leak into each other)."""
    return Agent(
        name="data_agent",
        model=build_model(),
        system_prompt=DATA_AGENT_PROMPT,
        tools=[query_json],
        callback_handler=None,  # no streaming to the console; the caller decides what to print
    )
