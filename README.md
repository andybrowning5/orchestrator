# Orchestrator Agent

General-purpose orchestrator that delegates to specialized sub-agents:

- **Web Research Agent** — web search, fact-checking, research briefings
- **Cadence** — task management, prioritization, scheduling

The orchestrator analyzes each request and routes it to the right specialist, then synthesizes the result for the user.

## Required API Keys

- `ANTHROPIC_API_KEY` — for the orchestrator's LLM reasoning

Sub-agents manage their own keys (Brave Search for web research, Anthropic for Cadence).

## Usage

```bash
primordial run https://github.com/andybrowning5/orchestrator
```

## Example

```
You: What are the latest developments in WebAssembly?
Orchestrator: [delegates to Web Research Agent, returns sourced briefing]

You: Add a task to read the WebAssembly spec by next Friday
Orchestrator: [delegates to Cadence, confirms task added]

You: Research Rust's WASM support and then add tasks to learn it
Orchestrator: [delegates research first, then creates tasks from findings]
```
