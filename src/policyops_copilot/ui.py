"""Simple web page for PolicyOps Copilot, for people who do not use a terminal.

Optional extra on top of the CLI (the assignment does not require a UI). Run with:
    uv run --group ui streamlit run src/policyops_copilot/ui.py

It reuses cli.ask(), so answers are exactly the same as on the command line.
"""

import logging
import re

import streamlit as st

from policyops_copilot.cli import ask
from policyops_copilot.config import get_settings
from policyops_copilot.llm import ModelConfigError

EXAMPLES = [
    "Can a contractor access production logs?",
    "Which vendors have access to PII?",
    "Which vendors receive PII in violation of the vendor policy?",
    "Is jade.omar's access grant allowed?",
]

# Cohere chat models (from Cohere's model list). Only command-a-03-2025 was tested with this project.
COHERE_MODELS = {
    "command-a-03-2025": "Command A (tested, recommended)",
    "command-a-plus-05-2026": "Command A+ (newest, untested here)",
    "command-a-reasoning-08-2025": "Command A Reasoning (slower, untested here)",
}

SECTION = re.compile(r"^(Answer|Reasoning|Sources):[ \t]*", re.MULTILINE)


class _ListHandler(logging.Handler):
    """Collects log lines in memory so the page can show them."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(self.format(record))


def run_question(question: str) -> tuple[str, list[str]]:
    """Answer one question and return (reply, log lines about delegations and tool calls)."""
    handler = _ListHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger = logging.getLogger("policyops_copilot")  # parent of the orchestrator's logger
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    try:
        return ask(question), handler.lines
    finally:
        logger.removeHandler(handler)


def split_sections(reply: str) -> dict[str, str]:
    """Split the reply into its Answer / Reasoning / Sources parts ({} if the format is unexpected)."""
    parts = SECTION.split(reply)  # ["", "Answer", "...", "Reasoning", "...", "Sources", "..."]
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def _use_example(question: str) -> None:
    st.session_state.question = question


# ---- page -------------------------------------------------------------------------------------

st.set_page_config(page_title="PolicyOps Copilot", page_icon="📋")
settings = get_settings()

with st.sidebar:
    st.header("Settings")
    provider = st.radio(
        "AI model provider",
        ["cohere", "ollama"],
        index=0 if settings.MODEL_PROVIDER == "cohere" else 1,
        format_func=lambda p: {"cohere": "Cohere (cloud)", "ollama": "Ollama (local / Colab)"}[p],
    )
    settings.MODEL_PROVIDER = provider  # shared cached settings: build_model() reads this
    if provider == "cohere":
        options = list(dict.fromkeys([settings.COHERE_MODEL_ID, *COHERE_MODELS]))  # keep a custom .env model
        settings.COHERE_MODEL_ID = st.selectbox("Model", options, format_func=lambda m: COHERE_MODELS.get(m, m))
    else:
        settings.OLLAMA_MODEL_ID = st.text_input("Model", settings.OLLAMA_MODEL_ID)
        settings.OLLAMA_MODEL_HOST = st.text_input("Server address", settings.OLLAMA_MODEL_HOST)
    show_logs = st.toggle("Show how the answer was found (technical log)")
    st.caption("Each question uses about 6-10 calls to the AI model.")

st.title("📋 PolicyOps Copilot")
st.write("Ask about company policies, vendors and access permissions. Every answer lists its sources.")

st.write("**Try an example:**")
columns = st.columns(2)
for i, example in enumerate(EXAMPLES):
    columns[i % 2].button(example, on_click=_use_example, args=(example,))

question = st.text_input("Your question", key="question", placeholder="e.g. Can a contractor access production logs?")

if st.button("Ask", type="primary", disabled=not question.strip()):
    with st.spinner("Checking policies and records..."):
        try:
            reply, logs = run_question(question.strip())
        except ModelConfigError as exc:
            st.error(f"Setup problem: {exc}")
            st.stop()
        except Exception as exc:  # network, bad key, rate limit, Ollama server down...
            st.error(f"The AI model could not be reached ({type(exc).__name__}). Please try again. Details: {exc}")
            st.stop()
    st.session_state.result = (question.strip(), reply, logs)  # survives reruns (e.g. toggling the log)

if "result" in st.session_state:
    asked, reply, logs = st.session_state.result
    st.divider()
    st.caption(f"Question: {asked}")
    sections = split_sections(reply)
    if sections:
        for title in ("Answer", "Reasoning", "Sources"):
            st.subheader(title)
            st.markdown(sections.get(title, "_(missing)_"))
    else:  # unexpected format: show the reply as it is
        st.markdown(reply)
    if show_logs:
        with st.expander("How the answer was found", expanded=True):
            st.code("\n".join(logs) or "(no log lines)", language=None)
