"""Orchestrator Agent: delegates to Cadence and Web Research sub-agents."""

import json
import os
import subprocess
import sys
from typing import Any

from deepagents import create_deep_agent
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool

load_dotenv()

CADENCE_URL = "https://github.com/andybrowning5/cadence"
WEB_RESEARCH_URL = "https://github.com/andybrowning5/web-research-agent"

SYSTEM_PROMPT = """\
You are an orchestrator agent. You do not answer questions directly when a \
sub-agent would do a better job. Instead you delegate to the right specialist:

- **delegate_research** — Use for any question that needs web search, current \
information, fact-checking, or research. The sub-agent will search the web and \
return a sourced briefing.
- **delegate_task** — Use for task management: adding tasks, listing tasks, \
prioritizing, scheduling, or organizing work. The sub-agent remembers tasks \
across sessions.

You CAN answer simple conversational messages (greetings, clarifications, \
follow-ups) yourself without delegating.

When you receive a sub-agent's response, synthesize it into a clear answer for \
the user. Add your own context or structure if it helps, but don't discard the \
sub-agent's work.

If a request involves both research AND task creation, call delegate_research \
first, then delegate_task with the findings.
"""


def _delegate(agent_url: str, message: str) -> str:
    """Spawn a sub-agent via primordial, send a message, return the response."""
    try:
        proc = subprocess.Popen(
            ["primordial", "run", agent_url, "--agent-read", "--yes"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        # Wait for ready
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            msg = json.loads(line)
            if msg.get("type") == "ready":
                break

        # Send message
        proc.stdin.write(json.dumps({
            "type": "message",
            "content": message,
            "message_id": "delegate-1",
        }) + "\n")
        proc.stdin.flush()

        # Collect response
        response = ""
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            msg = json.loads(line)
            if msg.get("type") == "response":
                response = msg.get("content", "")
                if msg.get("done"):
                    break
            elif msg.get("type") == "error":
                response = f"Sub-agent error: {msg.get('error', 'unknown')}"
                break

        # Shutdown
        proc.stdin.write(json.dumps({"type": "shutdown"}) + "\n")
        proc.stdin.flush()
        proc.wait(timeout=10)

        return response or "Sub-agent returned no response."

    except FileNotFoundError:
        return "Error: 'primordial' CLI not found. Is it installed?"
    except Exception as e:
        return f"Delegation error: {e}"


@tool
def delegate_research(query: str) -> str:
    """Delegate a research question to the Web Research Agent.

    Use this for any question requiring web search, current information,
    fact-checking, or in-depth research. The agent searches the web and
    returns a sourced briefing.

    Args:
        query: The research question or topic to investigate.
    """
    print(f"[orchestrator] delegating research: {query}", file=sys.stderr)
    return _delegate(WEB_RESEARCH_URL, query)


@tool
def delegate_task(instruction: str) -> str:
    """Delegate a task management request to Cadence.

    Use this for adding, listing, prioritizing, scheduling, or organizing
    tasks. Cadence remembers tasks across sessions.

    Args:
        instruction: The task management instruction (e.g., "Add a task to
            review the Q3 report by Friday").
    """
    print(f"[orchestrator] delegating task: {instruction}", file=sys.stderr)
    return _delegate(CADENCE_URL, instruction)


def get_model(model_name: str | None = None) -> Any:
    """Initialize the chat model."""
    if model_name:
        return init_chat_model(model_name)
    if os.getenv("ANTHROPIC_API_KEY"):
        return init_chat_model("anthropic:claude-sonnet-4-5-20250929")
    raise ValueError("No ANTHROPIC_API_KEY found.")


def create_orchestrator_agent(model_name: str | None = None) -> Any:
    """Create the orchestrator deep agent with delegation tools."""
    model = get_model(model_name)

    return create_deep_agent(
        model=model,
        tools=[delegate_research, delegate_task],
        system_prompt=SYSTEM_PROMPT,
    )
