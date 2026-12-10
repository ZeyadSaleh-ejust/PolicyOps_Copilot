"""Command-line entry point.

Responsibilities:
- Read a question (argument or interactive loop) and support a --verbose flag for logging.
- Build a fresh Orchestrator for each question and print its final answer.
- Show a clear message on model/API failures instead of a stack trace.
"""
