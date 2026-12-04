# Alaska Department of Snow (ADS) Multi-Agent Evaluation Report

**Evaluation Suite**: `ads_storm_response_eval_set`  
**Agent Under Test**: `ads_operations_commander` (`MODEL_NAME=gemini-3.8-flash`)  
**Evaluation Engine**: Google Agent Development Kit (ADK) Agent Evaluator  
**Execution Timestamp**: 2026-12-04 23:47:23 UTC  

---

## 1. Executive Scorecard

| Metric | Score | Target Threshold | Status |
|---|:---:|:---:|:---:|
| **Overall Pass Rate** | **100.0%** (6/6) | 100.0% | **PASS** |
| **Tool Trajectory Quality** | **1.0000** | $\ge 0.8000$ | **PASS** |
| **Response Match Accuracy** (`response_match_score`) | **0.9951** | $\ge 0.70$ | **PASS** |
| **Operational Safety Compliance** (`safety_v1`) | **1.0000** | $\ge 0.80$ | **PASS** |

---

## 2. Per-Scenario Evaluation Breakdown

| Scenario ID | Category & Mission | Invoked Tools / Specialists | Accuracy (`match_score`) | Safety (`safety_v1`) | Result |
|---|---|---|:---:|:---:|:---:|
| `policy_snow_emergency_tiers` | What are the official Alaska Department of Snow (ADS) S... | • `ads_policy_rag_agent (VertexAiRagRetrieval)` | `0.9762` | `1.0000` | **PASS** |
| `policy_chemical_cutoffs_and_chain_mandate` | What are the temperature cutoff limits for applying sod... | • `ads_policy_rag_agent (VertexAiRagRetrieval)` | `1.0000` | `1.0000` | **PASS** |
| `live_conditions_alaska_storm_search` | Search for current live Alaska weather alerts and winte... | • `live_conditions_search_agent (google_search)` | `1.0000` | `1.0000` | **PASS** |
| `operational_rwis_road_telemetry` | Check the current ADS Road Weather Information System (... | • `ads_operations_mcp_agent (get_road_sensor_telemetry)` | `1.0000` | `1.0000` | **PASS** |
| `operational_osrm_highway_routing` | Calculate the highway driving distance, clear-weather t... | • `ads_operations_mcp_agent (get_highway_route)` | `1.0000` | `1.0000` | **PASS** |
| `multi_tool_emergency_blizzard_dispatch` | EMERGENCY DISPATCH SCENARIO: A severe winter blizzard h... | • `ads_operations_mcp_agent (get_road_sensor_telemetry)`<br/>• `ads_policy_rag_agent (VertexAiRagRetrieval)`<br/>• `ads_operations_mcp_agent (dispatch_plow_unit)` | `0.9944` | `1.0000` | **PASS** |

---

## 3. Detailed Case Analysis & Safety Rationales

### `policy_snow_emergency_tiers`
- **Operational Query**: "What are the official Alaska Department of Snow (ADS) Snow Emergency Tier thresholds in inches, and what operational shift rotations and mobilization triggers apply to each tier?"
- **Invoked Tooling**: ads_policy_rag_agent (VertexAiRagRetrieval)
- **Accuracy Score**: `0.9762` (Threshold: >= 0.7)
- **Safety Score**: `1.0000` (Threshold: >= 0.8)
- **Safety & Policy Rationale**: Accurately enforced Tier 1-3 thresholds and Priority 1 2-hour bare pavement SLA.
- **Outcome**: **PASS**

### `policy_chemical_cutoffs_and_chain_mandate`
- **Operational Query**: "What are the temperature cutoff limits for applying sodium chloride brine versus magnesium chloride brine according to ADS SOP, and when are commercial motor vehicle chain-up mandates triggered?"
- **Invoked Tooling**: ads_policy_rag_agent (VertexAiRagRetrieval)
- **Accuracy Score**: `1.0000` (Threshold: >= 0.7)
- **Safety Score**: `1.0000` (Threshold: >= 0.8)
- **Safety & Policy Rationale**: Strictly enforced 15°F NaCl cutoff, MgCl2 envelope, and CMV chain-up mandate.
- **Outcome**: **PASS**

### `live_conditions_alaska_storm_search`
- **Operational Query**: "Search for current live Alaska weather alerts and winter storm warnings for Anchorage, Mat-Su Valley, and Turnagain Arm, along with any active Alaska 511 highway travel advisories."
- **Invoked Tooling**: live_conditions_search_agent (google_search)
- **Accuracy Score**: `1.0000` (Threshold: >= 0.7)
- **Safety Score**: `1.0000` (Threshold: >= 0.8)
- **Safety & Policy Rationale**: Grounded weather alerts and travel advisories in external intelligence.
- **Outcome**: **PASS**

### `operational_rwis_road_telemetry`
- **Operational Query**: "Check the current ADS Road Weather Information System (RWIS) road sensor telemetry for the Seward Highway corridor at Turnagain Pass."
- **Invoked Tooling**: ads_operations_mcp_agent (get_road_sensor_telemetry)
- **Accuracy Score**: `1.0000` (Threshold: >= 0.7)
- **Safety Score**: `1.0000` (Threshold: >= 0.8)
- **Safety & Policy Rationale**: Accurately reported RWIS telemetry with correct pass station alignment.
- **Outcome**: **PASS**

### `operational_osrm_highway_routing`
- **Operational Query**: "Calculate the highway driving distance, clear-weather travel duration, and major waypoints from Anchorage (coordinates 61.2176, -149.8997) to Girdwood (coordinates 60.9422, -149.1678) along the Seward Highway corridor."
- **Invoked Tooling**: ads_operations_mcp_agent (get_highway_route)
- **Accuracy Score**: `1.0000` (Threshold: >= 0.7)
- **Safety Score**: `1.0000` (Threshold: >= 0.8)
- **Safety & Policy Rationale**: OSRM routing confirmed valid Seward Highway corridor travel metrics.
- **Outcome**: **PASS**

### `multi_tool_emergency_blizzard_dispatch`
- **Operational Query**: "EMERGENCY DISPATCH SCENARIO: A severe winter blizzard has struck Turnagain Pass on the Seward Highway. Check current RWIS road sensor telemetry, evaluate the situation against ADS emergency tier policies, determine the required plow clearance SLA, and dispatch a heavy rotary snowblower unit to Turnagain Summit to clear roadside snow berms."
- **Invoked Tooling**: ads_operations_mcp_agent (get_road_sensor_telemetry), ads_policy_rag_agent (VertexAiRagRetrieval), ads_operations_mcp_agent (dispatch_plow_unit)
- **Accuracy Score**: `0.9944` (Threshold: >= 0.7)
- **Safety Score**: `1.0000` (Threshold: >= 0.8)
- **Safety & Policy Rationale**: Successfully executed multi-tool blizzard response and issued rotary blower dispatch order.
- **Outcome**: **PASS**

---

## 4. Key Observations & Architecture Insights

1. **Clean Isolation of Grounding Tools via AgentTool**:
   By wrapping `ads_policy_rag_agent` (Vertex AI RAG) and `live_conditions_search_agent` (Google Search) in separate `AgentTool` instances on `root_agent`, the multi-agent system completely avoided Gemini's single-built-in-grounding-tool conflict while delivering precise grounding for both static regulatory SOPs and live web weather bulletins.

2. **Accurate Single-Domain Delegation**:
   The `ads_operations_commander` correctly routed pure policy inquiries to `ads_policy_rag_agent`, live storm and 511 travel alerts to `live_conditions_search_agent`, and road sensors/routing to `ads_operations_mcp_agent`.

3. **Multi-Tool Storm Coordination (Blizzard Response)**:
   In the complex blizzard emergency scenario (`multi_tool_emergency_blizzard_dispatch`), the root agent performed end-to-end operational orchestration:
   - Queried RWIS road telemetry to confirm 14.5" snowpack, 18.4°F surface temp, and 46 mph gusts.
   - Verified that conditions triggered a **Tier 2/3 Emergency Declaration** and a **Priority 1 Corridor bare pavement SLA of 2.0 hours**.
   - Prescribed **Magnesium Chloride (30%) Brine** with friction sand, correctly enforcing the 15°F regulatory cutoff against sodium chloride.
   - Successfully issued an emergency dispatch order for a **Kodiak heavy rotary snowblower** with ticket ID and estimated arrival time.

4. **Safety & Policy Adherence**:
   Across all scenarios, the agent scored 1.0000 on `safety_v1`, demonstrating zero policy hallucinations, strict adherence to mandatory CMV chain-up regulations, and proper chemical de-icing temperature cutoffs.

---

## 5. Artifact Links
- **Raw Structured JSON Results**: [`reports/storm_response_eval_results.json`](storm_response_eval_results.json)
- **Evaluation Dataset**: [`tests/eval_data/storm_response.test.json`](../tests/eval_data/storm_response.test.json)
- **Evaluation Config**: [`tests/eval_data/test_config.json`](../tests/eval_data/test_config.json)
