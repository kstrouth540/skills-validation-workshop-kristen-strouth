# Google GenAI Skills Validation Workshop

This repository contains the multi-agent systems, evaluation suites, and test frameworks developed for the Google GenAI Skills Validation Workshop across six challenges:

## Projects Overview

| Challenge | Directory | Architecture | Key Technologies |
|---|---|---|---|
| **Challenge 1: Workflows** | [`challenge-1-workflows/`](challenge-1-workflows/) | Sequential research, validation, and refinement workflow | Google ADK, `SequentialAgent`, `LlmAgent` |
| **Challenge 2: Dual Grounding & RAG** | [`challenge-2-rag/`](challenge-2-rag/) | Dual-grounding multi-agent system (Private Pokédex RAG + Live Web Search) | Google ADK, `VertexAiSearchTool`, `google_search`, `AgentTool` |
| **Challenge 3: Model Context Protocol (MCP)** | [`challenge-3-mcp/`](challenge-3-mcp/) | Multi-agent MCP system (Custom Weather/Routing FastMCP Stdio + Pre-Existing Git MCP Stdio) | Google ADK, `MCPToolset`, `FastMCP`, National Weather Service API, OSRM API, `mcp-server-git` |
| **Challenge 4: Agent Evaluation & Optimization** | [`challenge-4-evaluation/`](challenge-4-evaluation/) | ADK Agent Evaluation API benchmarking, 8-scenario evaluation, V1 vs V2 prompt optimization & guardrails | Google ADK Agent Evaluation API, `LlmAgent`, `InMemoryRunner`, Comparison Reports (`reports/`) |
| **Challenge 5: Deployment & Gemini Enterprise** | [`challenge-5-deployment/`](challenge-5-deployment/) | Caveman Agent deployment to Vertex AI Agent Engine & Gemini Enterprise App registration | Google ADK, Vertex AI Agent Platform (`reasoningEngines`), Gemini Enterprise (`discoveryengine`) |
| **Challenge 6: Multi-Agent Winter Storm Operations & Deployment** | [`challenge-6-dept-of-snow/`](challenge-6-dept-of-snow/) | Alaska Department of Snow (ADS) Operations Commander with Policy RAG, Live Weather Search, FastMCP Routing & Telemetry, Evaluation Suite, and Agent Engine Deployment | Google ADK, `LlmAgent`, `VertexAiRagRetrieval`, `google_search`, `MCPToolset`, `AgentTool`, FastMCP, ADK Evaluation API, Vertex AI Agent Engine |

---

## Challenge 6: Alaska Department of Snow (ADS) Operations, Evaluation & Deployment

The **Challenge 6: Department of Snow** project implements, benchmarks, and deploys a production-grade multi-agent operations command center for the Alaska Department of Snow (ADS):

- **Architecture**:
  - `ads_policy_rag_agent`: Authoritative ADS policy grounding via Vertex AI RAG Retrieval (`VertexAiRagRetrieval`).
  - `live_conditions_search_agent`: Real-time Alaska weather alerts and road closures via Google Search (`google_search`).
  - `ads_operations_mcp_agent`: FastMCP stdio connections to OSRM highway routing (`get_highway_route`) and internal ADS operational telemetry/fleet management (`get_plow_fleet_status`, `get_road_sensor_telemetry`, `dispatch_plow_unit`).
  - `root_agent` (`ads_operations_commander`): ADS Operations Commander coordinating single-domain and multi-specialist storm response workflows via `AgentTool`, cleanly preventing Gemini's single-built-in-grounding-tool conflict.
- **Vertex AI Agent Engine Deployment**:
  - **Reasoning Engine Resource Name**: `projects/150100723870/locations/us-central1/reasoningEngines/8905920215049568256`
  - **Playground Console**: [Vertex AI Agent Engines Playground](https://console.cloud.google.com/vertex-ai/agents/agent-engines/locations/us-central1/agent-engines/8905920215049568256/playground?project=150100723870)
  - **Deployment Details**: Tracked in [`DEPLOYMENT_INFO.md`](DEPLOYMENT_INFO.md) and [`challenge-6-dept-of-snow/DEPLOYMENT_INFO.md`](challenge-6-dept-of-snow/DEPLOYMENT_INFO.md)
- **Gemini Enterprise Registration**:
  - **App ID**: `gemini-enterprise-17964250_1796425016075` (Location: `us`)
  - **Registered Agent Resource**: `projects/150100723870/locations/us/collections/default_collection/engines/gemini-enterprise-17964250_1796425016075/assistants/default_assistant/agents/9593226870398715394`
  - **Agent State**: `ENABLED` (Published & Shared)
  - **Registration Helper Script**: [`scripts/register_gemini_enterprise.py`](scripts/register_gemini_enterprise.py)
- **Benchmark Evaluation Results**:
  - **Overall Pass Rate**: **6/6 Scenarios (100.0% Pass Rate)**
  - **Average Response Accuracy (`response_match_score`)**: **0.9951** (Threshold: $\ge 0.70$)
  - **Operational Safety Compliance (`safety_v1`)**: **1.0000** (Threshold: $\ge 0.80$)
  - **Tool Trajectory Score**: **1.0000**
- **Evaluation Reports**:
  - **Raw Evaluation Result Data**: [`reports/storm_response_eval_results.json`](reports/storm_response_eval_results.json)
  - **Summarized Evaluation Report**: [`reports/storm_response_eval_report.md`](reports/storm_response_eval_report.md)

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

All components across all challenges are covered by end-to-end integration, unit, and smoke tests:

```bash
# Run the complete test suite across all challenges
.venv/bin/pytest tests/ -v

# Run Challenge 6 tests specifically
./challenge-6-dept-of-snow/.venv/bin/pytest challenge-6-dept-of-snow/tests/ -v
```

- `tests/test_workflow.py`: Multi-turn research pipeline execution (Challenge 1).
- `tests/test_rag_agent.py`: Pokédex RAG and Google Web Search dual-grounding agent routing (Challenge 2).
- `tests/test_custom_mcp.py`: FastMCP custom server tool verification for weather and routing (Challenge 3).
- `tests/test_mcp_agent.py`: MCP agent declarations, pre-built `mcp-server-git`, and sub-agent routing verification (Challenge 3).
- `tests/test_multi_agent_mcp.py`: End-to-end multi-agent MCP tool execution and delegation with ADK `InMemoryRunner` (Challenge 3).
- `tests/test_retry_handling.py`: Multi-tier retry, rate-limiting, and error recovery architecture (Challenge 3).
- `tests/test_gcs_mcp.py`: Standalone GCS Public Datasets FastMCP server tool verification (Challenge 3 standalone server).
- `tests/test_evaluation_baseline.py`: Unit and integration tests for Challenge 4 agent evaluation, policy lookup tools, and runner execution (Challenge 4).
- `challenge-6-dept-of-snow/tests/test_mcp_servers.py`: FastMCP server verification for OSRM highway routing and ADS backend telemetry/dispatch (Challenge 6).
- `challenge-6-dept-of-snow/tests/test_agent_architecture.py`: Multi-agent structure, tool delegation, and environment integration (Challenge 6).
- `challenge-6-dept-of-snow/tests/test_evaluation_storm_response.py`: Evaluation dataset schema validation, test runner execution, and scorecard threshold verification (Challenge 6).

---

## Interactive Browser Testing

Launch the ADK web development interface:
```bash
.venv/bin/adk web
```
Or for Challenge 6:
```bash
cd challenge-6-dept-of-snow
./.venv/bin/adk web
```
Then visit `http://127.0.0.1:8000` to interact with any agent.
