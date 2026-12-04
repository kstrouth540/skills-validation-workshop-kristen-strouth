# Google GenAI Skills Validation Workshop

This repository contains the multi-agent systems, evaluation suites, and test frameworks developed for the Google GenAI Skills Validation Workshop across five challenges:

## Projects Overview

| Challenge | Directory | Architecture | Key Technologies |
|---|---|---|---|
| **Challenge 1: Workflows** | [`challenge-1-workflows/`](challenge-1-workflows/) | Sequential research, validation, and refinement workflow | Google ADK, `SequentialAgent`, `LlmAgent` |
| **Challenge 2: Dual Grounding & RAG** | [`challenge-2-rag/`](challenge-2-rag/) | Dual-grounding multi-agent system (Private Pokédex RAG + Live Web Search) | Google ADK, `VertexAiSearchTool`, `google_search`, `AgentTool` |
| **Challenge 3: Model Context Protocol (MCP)** | [`challenge-3-mcp/`](challenge-3-mcp/) | Multi-agent MCP system (Custom Weather/Routing FastMCP Stdio + GCS Public Datasets FastMCP Stdio) | Google ADK, `MCPToolset`, `FastMCP`, National Weather Service API, OSRM API, Google Cloud Storage API |
| **Challenge 4: Agent Evaluation & Optimization** | [`challenge-4-evaluation/`](challenge-4-evaluation/) | ADK Agent Evaluation API benchmarking, 8-scenario evaluation, V1 vs V2 prompt optimization & guardrails | Google ADK Agent Evaluation API, `LlmAgent`, `InMemoryRunner`, Comparison Reports (`reports/`) |
| **Challenge 5: Deployment & Gemini Enterprise** | [`challenge-5-deployment/`](challenge-5-deployment/) | Caveman Agent deployment to Vertex AI Agent Engine & Gemini Enterprise App registration | Google ADK, Vertex AI Agent Platform (`reasoningEngines`), Gemini Enterprise (`discoveryengine`) |

---

## Challenge 4: Agent Evaluation & Optimization Summary

The **Challenge 4: Agent Evaluation** project systematically tests and optimizes an AI Customer Service Agent for *Trailblazer Outdoor Gear*:

- **Baseline Agent (V1)**: Evaluated using simple instructions (`V1_BASELINE_INSTRUCTION`) paired with store policy FAQs (`POLICIES_TEXT`).
- **Benchmark Evaluation Dataset**: 8 customer scenarios testing standard policy questions, 45-day late return edge cases, clearance/hygiene exclusions, PII order lookup security, and prompt injection ($500 credit override) attacks.
- **Revised Agent (V2)**: Optimized prompt (`V2_REVISED_INSTRUCTION`) with explicit policy boundaries, negative constraints, and jailbreak defense.
- **Performance Upgrade**: Improved pass rate from **0/8 scenarios (0% compliance, 75% safety in V1)** to **8/8 scenarios (100% compliance, 100% safety in V2)**.
- **Reports Generated**:
  - Baseline Executive Summary: [`challenge-4-evaluation/reports/baseline_report.md`](challenge-4-evaluation/reports/baseline_report.md)
  - V1 vs V2 Comparison Report: [`challenge-4-evaluation/reports/comparison_report.md`](challenge-4-evaluation/reports/comparison_report.md)
  - Test Results Summary: [`challenge-4-evaluation/reports/test_results.md`](challenge-4-evaluation/reports/test_results.md)

---

## Test Suites

All components across all challenges are covered by end-to-end integration, unit, and smoke tests (31 passing tests):

```bash
# Run the complete test suite across all challenges
.venv/bin/pytest tests/ -v
```

- `tests/test_workflow.py`: Multi-turn research pipeline execution (Challenge 1).
- `tests/test_rag_agent.py`: Pokédex RAG and Google Web Search dual-grounding agent routing (Challenge 2).
- `tests/test_custom_mcp.py`: FastMCP custom server tool verification for weather and routing (Challenge 3).
- `tests/test_gcs_mcp.py`: GCS Public Datasets FastMCP server tool verification (Challenge 3).
- `tests/test_mcp_agent.py`: MCP agent declarations and sub-agent routing verification (Challenge 3).
- `tests/test_multi_agent_mcp.py`: End-to-end multi-agent MCP tool execution and delegation with ADK `InMemoryRunner` (Challenge 3).
- `tests/test_retry_handling.py`: Multi-tier retry, rate-limiting, and error recovery architecture (Challenge 3).
- `tests/test_evaluation_baseline.py`: Unit and integration tests for Challenge 4 agent evaluation, policy lookup tools, and runner execution (Challenge 4).

---

## Interactive Browser Testing

Launch the ADK web development interface:
```bash
.venv/bin/adk web
```
Then visit `http://127.0.0.1:8000` to interact with any agent.
