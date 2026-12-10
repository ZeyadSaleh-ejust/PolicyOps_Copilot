"""Builder for the Policy Agent: an LLM that can only search the policy documents."""

from strands import Agent

from policyops_copilot.agents.prompts import POLICY_AGENT_PROMPT
from policyops_copilot.llm import build_model
from policyops_copilot.tools.policy_tools import search_policies


def build_policy_agent() -> Agent:
    """Return a new Policy Agent.

    A new agent per question means an empty conversation history, so one question's
    evidence can never leak into the next answer.
    """
    return Agent(
        name="policy_agent",
        model=build_model(),
        system_prompt=POLICY_AGENT_PROMPT,
        tools=[search_policies],
        callback_handler=None,  # no streaming to the console; the caller decides what to print
    )
