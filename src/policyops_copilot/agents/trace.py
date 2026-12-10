"""Read which tools an agent called, from its conversation history.

Strands stores each model request to run a tool as a {"toolUse": {"name", "input", ...}}
content block in agent.messages. Used by the live checks now and for --verbose logging later.
"""

from typing import Any

from strands import Agent


def tool_calls(agent: Agent) -> list[tuple[str, Any]]:
    """Return (tool name, input) for every tool call in the agent's history, in order."""
    return [
        (block["toolUse"]["name"], block["toolUse"]["input"])
        for message in agent.messages
        for block in message.get("content", [])
        if "toolUse" in block
    ]
