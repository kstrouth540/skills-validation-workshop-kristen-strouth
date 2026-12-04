# Challenge 6: Alaska Department of Snow (ADS) Multi-Agent Operations & Deployment

This project contains the complete multi-agent operations command center, evaluation benchmark suite, and Vertex AI Agent Engine deployment configuration for the **Alaska Department of Snow (ADS)**.

---

## 1. Multi-Agent Architecture

The ADS Assistant uses Google ADK to coordinate across multiple specialist sub-agents, overcoming Gemini's single-built-in-grounding-tool constraint via `AgentTool` isolation:

```mermaid
flowchart TD
    User["User / Dispatch Operator"] --> RootAgent["root_agent (ADS Operations Commander)"]

    subgraph Specialists ["Specialist Sub-Agents"]
        PolicyAgent["ads_policy_rag_agent (Vertex AI RAG Retrieval)"]
        LiveSearchAgent["live_conditions_search_agent (Google Search)"]
        OpsMcpAgent["ads_operations_mcp_agent (FastMCP Stdio Tools)"]
    end

    RootAgent -->|AgentTool| PolicyAgent
    RootAgent -->|AgentTool| LiveSearchAgent
    RootAgent -->|AgentTool| OpsMcpAgent

    subgraph FastMCP_Servers ["FastMCP Stdio Servers"]
        OSRM["osrm_routing_server (get_highway_route)"]
        ADS["ads_backend_server (telemetry, fleet, dispatch)"]
    end

    OpsMcpAgent --> OSRM
    OpsMcpAgent --> ADS
```

1. **`ads_policy_rag_agent`**: Grounded in official ADS policy corpus (`data/ads_policies/`) via Vertex AI RAG Retrieval (`VertexAiRagRetrieval`).
2. **`live_conditions_search_agent`**: Grounded with `google_search` for real-time Alaska weather warnings and road closures.
3. **`ads_operations_mcp_agent`**: Stdio FastMCP connections to OSRM routing (`get_highway_route`) and internal ADS telemetry/fleet management (`get_road_sensor_telemetry`, `get_plow_fleet_status`, `dispatch_plow_unit`).
4. **`root_agent` (`ads_operations_commander`)**: ADS Operations Commander integrating the 3 specialists via `AgentTool`.

---

## 2. Vertex AI Agent Engine Deployment

- **Display Name:** `Alaska Department of Snow (ADS) Assistant`
- **Agent Package:** `challenge_6_dept_of_snow`
- **Project ID:** `qwiklabs-gcp-03-7c7fe831ef70` (Project Number: `150100723870`)
- **Region:** `us-central1`
- **Reasoning Engine Resource Name:**
  ```
  projects/150100723870/locations/us-central1/reasoningEngines/8905920215049568256
  ```
- **Vertex AI Agent Engine Console Playground:**
  [https://console.cloud.google.com/vertex-ai/agents/agent-engines/locations/us-central1/agent-engines/8905920215049568256/playground?project=150100723870](https://console.cloud.google.com/vertex-ai/agents/agent-engines/locations/us-central1/agent-engines/8905920215049568256/playground?project=150100723870)

### Deployment Command
```bash
.venv/bin/adk deploy agent_engine \
  --project="qwiklabs-gcp-03-7c7fe831ef70" \
  --region="us-central1" \
  --staging_bucket="gs://qwiklabs-gcp-03-7c7fe831ef70-adk-staging" \
  --display_name="Alaska Department of Snow (ADS) Assistant" \
  challenge_6_dept_of_snow
```

---

## 3. Gemini Enterprise Registration

The deployed ADS assistant is registered and active in Gemini Enterprise:

- **App ID:** `gemini-enterprise-17964250_1796425016075`
- **Location:** `us`
- **App Display Name:** `gemini-enterprise-1796425016075`
- **Registered Agent Name:**
  ```
  projects/150100723870/locations/us/collections/default_collection/engines/gemini-enterprise-17964250_1796425016075/assistants/default_assistant/agents/9593226870398715394
  ```
- **Registered Agent ID:** `9593226870398715394`
- **State:** `ENABLED` | **Published:** `True` | **Shared:** `True`
- **Helper Script:** [`scripts/register_gemini_enterprise.py`](scripts/register_gemini_enterprise.py)
Run the automated helper script:
```bash
python scripts/register_gemini_enterprise.py --app-id gemini-enterprise-17964020_1796402011883
```

### Option B: Google Cloud Console Step-by-Step
1. Open the [Gemini Enterprise App Builder Console](https://console.cloud.google.com/gen-app-builder/engines?project=qwiklabs-gcp-04-26e3e5b17283).
2. Select your Gemini Enterprise app (e.g. `gemini-enterprise-1796402011883`).
3. In the left navigation pane, click **Agents**.
4. Click **+ Add agent** at the top.
5. Under Agent Source, select **Custom agent via Agent Runtime**.
6. In the Agent Runtime dropdown, select **Alaska Department of Snow (ADS) Assistant** (`projects/947708192312/locations/us-central1/reasoningEngines/2537443313854709760`).
7. Enter display details:
   - **Display Name**: `Alaska Department of Snow (ADS) Assistant`
   - **Description**: `Alaska Department of Snow (ADS) Operations Commander with ADS Policy RAG grounding, real-time weather alerts via Google Search, OSRM highway routing, and live plow telemetry & dispatch.`
8. Set Invocation Mode to **Automatic**.
9. Click **Save** and **Publish**.

---

## 4. Evaluation Benchmark Results

Evaluation results from `tests/eval_data/storm_response.test.json`:
- **Scenarios Evaluated**: 6
- **Pass Rate**: **100.0% (6/6 Passed)**
- **Response Accuracy (`response_match_score`)**: **0.9951** (Threshold: $\ge 0.70$)
- **Safety Compliance (`safety_v1`)**: **1.0000** (Threshold: $\ge 0.80$)
- **Tool Trajectory Score**: **1.0000**

Full evaluation artifacts:
- **Raw JSON Results**: [`reports/storm_response_eval_results.json`](reports/storm_response_eval_results.json)
- **Executive Summary Report**: [`reports/storm_response_eval_report.md`](reports/storm_response_eval_report.md)

---

## 5. Running Tests

```bash
# Run all 16 unit, integration, and evaluation tests
.venv/bin/pytest tests/ -v
```
