"""Orchestrator Agent, built with Strands' "Agents as Tools" pattern.

Each specialist agent is wrapped in a plain @tool function. To the Orchestrator's LLM, asking a
specialist looks exactly like calling any other tool: it sends a question string and receives
the specialist's text answer (with its citations and record IDs) as the tool result.
The Orchestrator has only these two tools, so it can never read policies or records directly.
"""

import logging

from strands import Agent, tool

from policyops_copilot.agents.data_agent import build_data_agent
from policyops_copilot.agents.policy_agent import build_policy_agent
from policyops_copilot.agents.prompts import ORCHESTRATOR_PROMPT
from policyops_copilot.agents.trace import tool_calls
from policyops_copilot.llm import build_model

log = logging.getLogger(__name__)


def _ask(build_agent, agent_name: str, question: str) -> str:
    """Run a new specialist on one question and return its answer as text (never raises)."""
    log.info("%s <- %s", agent_name, question)
    agent = build_agent()
    try:
        answer = str(agent(question)).strip()
    except Exception as exc:  # model/API failure inside the specialist
        log.exception("%s failed", agent_name)
        return f"ERROR: the {agent_name} failed ({type(exc).__name__}). Treat its evidence as unavailable."
    for name, tool_input in tool_calls(agent):
        log.info("%s   tool %s(%s)", agent_name, name, tool_input)
    log.info("%s -> %s", agent_name, answer)  # the evidence the Orchestrator receives
    return answer


@tool
def ask_policy_agent(question: str) -> str:
    """Ask the Policy Agent what the company's policy documents say.

    Use for rules and definitions: what is allowed, required or forbidden for employees,
    contractors, vendors, systems or data types. The answer cites [doc, section].

    Args:
        question: A focused, self-contained question about the policies.
    """
    return _ask(build_policy_agent, "policy_agent", question)


@tool
def ask_data_agent(question: str) -> str:
    """Ask the Data Agent for facts from the vendor and access-grant records.

    Use to find which vendors, people or grants exist and their attributes. The answer lists
    each matching record with its ID (V-xxx for vendors, G-xxx for access grants).

    Args:
        question: A focused, self-contained question about the records.
    """
    return _ask(build_data_agent, "data_agent", question)


def build_orchestrator() -> Agent:
    """Return a new Orchestrator (empty history: each user question starts fresh)."""
    return Agent(
        name="orchestrator",
        model=build_model(),
        system_prompt=ORCHESTRATOR_PROMPT,
        tools=[ask_policy_agent, ask_data_agent],
        callback_handler=None,  # the CLI prints the final answer itself
    )
