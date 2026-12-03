# Google GenAI Skills Validation Workshop

This repository contains the multi-agent systems and test suites developed for the Google GenAI Skills Validation Workshop across three challenges:

## Projects Overview

| Challenge | Directory | Architecture | Key Technologies |
|---|---|---|---|
| **Challenge 1: Workflows** | [`challenge-1-workflows/`](challenge-1-workflows/) | Sequential research, validation, and refinement workflow | Google ADK, `SequentialAgent`, `LlmAgent` |
| **Challenge 2: Dual Grounding & RAG** | [`challenge-2-rag/`](challenge-2-rag/) | Dual-grounding multi-agent system (Private Pokédex RAG + Live Web Search) | Google ADK, `VertexAiSearchTool`, `google_search`, `AgentTool` |
| **Challenge 3: Model Context Protocol (MCP)** | [`challenge-3-mcp/`](challenge-3-mcp/) | Multi-agent MCP system (Custom FastMCP Stdio + Google Managed BigQuery Streamable HTTP) | Google ADK, `MCPToolset`, `FastMCP`, National Weather Service API, OSRM API, BigQuery MCP |

---

## Test Suites

All components are covered by end-to-end integration and smoke tests:

```bash
# Run the complete test suite across all challenges
.venv/bin/pytest tests/ -v
```

- `tests/test_workflow.py`: Multi-turn research pipeline execution.
- `tests/test_rag_agent.py`: Pokédex RAG and Google Web Search dual-grounding agent routing.
- `tests/test_custom_mcp.py`: FastMCP custom server tool verification (weather + routing).
- `tests/test_mcp_agent.py`: Agent declarations and routing verification.
- `tests/test_multi_agent_mcp.py`: End-to-end multi-agent MCP tool execution and delegation with ADK `InMemoryRunner`.

---

## Interactive Browser Testing

Launch the ADK web development interface:
```bash
.venv/bin/adk web
```
Then visit `http://127.0.0.1:8000` to interact with any agent.
