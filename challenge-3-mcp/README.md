# Challenge 3: Multi-Agent MCP System (Weather, Routing & Official Pre-Built Git MCP Server)

This project implements a multi-agent system powered by the **Model Context Protocol (MCP)** using **Google Agent Development Kit (ADK)** and `gemini-2.5-flash`.

The system coordinates specialized sub-agents connected to two distinct Model Context Protocol (MCP) servers:
1. **Local Custom FastMCP Server (`mcp_server/server.py`)**: A student-authored FastMCP server providing live US weather forecasts (NWS) and driving directions (OSRM) over **stdio transport**.
2. **Pre-Existing Third-Party MCP Server (`mcp-server-git`)**: An **existing reference MCP server provided by the Model Context Protocol organization** (`github.com/modelcontextprotocol/servers`) distributed on PyPI. It provides out-of-the-box repository inspection, commit logs, file diffs, and branch querying over **stdio transport** without requiring any cloud IAM credentials or API keys.

*(Note: `mcp_server/gcs_server.py` is also preserved in the repository as an additional standalone server for Google Cloud Storage public buckets).*

---

## Architecture Overview

```
                                +----------------------+
                                |      root_agent      |
                                |   (Coordinator LLM)  |
                                +----------+-----------+
                                           |
                    +----------------------+----------------------+
                    | (sub_agents)                                | (sub_agents)
                    v                                             v
+-----------------------------------+           +-----------------------------------+
|     weather_and_routing_agent     |           |       git_repository_agent        |
|             (LlmAgent)            |           |             (LlmAgent)            |
+-----------------+-----------------+           +-----------------+-----------------+
                  |                                               |
                  | (StdioConnectionParams)                       | (StdioConnectionParams)
                  v                                               v
   +------------------------------+                +------------------------------+
   |  Local Custom FastMCP Server |                | Official Reference MCP Server|
   |  (mcp_server/server.py)      |                | (mcp-server-git via uvx/uv)  |
   +--------------+---------------+                +--------------+---------------+
                  |                                               |
      +-----------+-----------+                      +------------+------------+
      |                       |                      |            |            |
      v                       v                      v            v            v
[get_weather_forecast]  [get_routing_directions] [git_status]  [git_log]  [git_show / git_diff]
  (api.weather.gov)       (project-osrm.org)        (Model Context Protocol Organization)
```

---

## MCP Servers & Tool Specifications

### 1. Local Custom FastMCP Server (`mcp_server/server.py`)
- **Transport**: `stdio` (launched as a subprocess via Python `sys.executable`).
- **Framework**: `mcp.server.fastmcp.FastMCP`.
- **Available Tools**:
  - `get_weather_forecast(latitude: float, longitude: float) -> str`:
    - Queries the National Weather Service (NWS) API (`https://api.weather.gov/points/{lat},{lon}`).
    - Returns a summary of upcoming forecast periods (temperature, wind, precipitation, and conditions).
    - Gracefully handles non-US coordinates and HTTP errors with retries.
  - `get_routing_directions(start_lon: float, start_lat: float, end_lon: float, end_lat: float) -> str`:
    - Queries the public OSRM routing engine (`http://router.project-osrm.org/route/v1/driving/...`).
    - Returns total distance in miles/km, estimated travel duration in minutes, and step-by-step turn directions.

### 2. Pre-Existing Third-Party MCP Server (`mcp-server-git`)
- **Publisher**: Official reference implementation by the **Model Context Protocol organization** (`github.com/modelcontextprotocol/servers`).
- **Transport**: `stdio` (executed via `/Users/kristen.strouth/.local/bin/uv run --with mcp-server-git python -m mcp_server_git --repository <repo_root>`).
- **Authentication**: None required (local repository Git inspection).
- **Available Tools**:
  - `git_status`: Inspects repository branch status and modified/staged files.
  - `git_log`: Retrieves commit history, author, dates, and commit messages.
  - `git_show`: Inspects commit details, diffs, and changes for a revision (e.g. `HEAD`).
  - `git_diff`: Displays unstaged or staged git differences.
  - `git_branch`: Lists active repository branches.

---

## Agents Implementation

Defined in `challenge_3_mcp/agent.py`:

| Agent | Type | Tools / MCP Connection | Role & Responsibilities |
|---|---|---|---|
| `root_agent` | `LlmAgent` | `sub_agents=[weather_and_routing_agent, git_repository_agent]` | Master coordinator and router. Analyzes user intent and dispatches queries to the appropriate specialist agent or coordinates multi-part requests across live weather and repository history. |
| `weather_and_routing_agent` | `LlmAgent` | `MCPToolset` (Stdio: `mcp_server/server.py`) | Real-time weather and travel specialist. Converts location names into geographic coordinates and invokes `get_weather_forecast` or `get_routing_directions`. |
| `git_repository_agent` | `LlmAgent` | `MCPToolset` (Stdio: `mcp-server-git`) | Repository and version control specialist. Connects directly to the official pre-built `mcp-server-git` to inspect commit logs, branch statuses, and repository revisions. |

*(Note: `bigquery_data_agent` and `google_public_data_agent` are aliased to `git_repository_agent` for full backward compatibility).*

---

## Multi-Tier Retry Architecture (429 & Quota Resilience)

To guarantee high availability and prevent transient rate-limiting failures, the system implements a **multi-tier resilience and rate-limit mitigation architecture**:

```
+-----------------------------------------------------------------------------------+
| 1. Dynamic Tool Caching (tool_list_cache_ttl_seconds = 300.0s)                   |
|    - Caches MCP tool definitions for 300s to eliminate redundant discovery calls.|
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
| 2. Gemini Model Adapter Tier (google.genai.types.HttpRetryOptions)               |
|    - Intercepts 429 RESOURCE_EXHAUSTED and transient 5xx status codes.            |
|    - Exponential backoff: ~2s, 4s, 8s, 16s, 30s (total > 60s).                   |
|    - Configured via: GEMINI_RETRY_ATTEMPTS, GEMINI_RETRY_INITIAL_DELAY, etc.       |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
| 3. ADK Agent Turn Tier (google.adk.workflow.RetryConfig)                          |
|    - Attached to all agents (max_attempts=4, backoff_factor=2.0, jitter=1.0).     |
|    - Automatically retries failed agent turns and LLM step executions.            |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
| 4. MCP Tool Layer Tier (_fetch_with_retry in FastMCP)                             |
|    - Protects downstream REST endpoints (api.weather.gov & OSRM).                 |
|    - Retries HTTP 429 (Too Many Requests) and 503 (Service Unavailable).          |
|    - Dynamic 'Retry-After' header support and jitter backoff algorithm.          |
+-----------------------------------------------------------------------------------+
```

---

## Sample Prompts to Test Each Route

### Route 1: Live US Weather Forecast (FastMCP stdio)
```text
What is the upcoming weather forecast for Blacksburg, VA?
```
*Expected Behavior*: `root_agent` delegates to `weather_and_routing_agent`, which converts Blacksburg, VA to `(37.2296, -80.4139)`, calls `get_weather_forecast`, and summarizes the temperature and upcoming conditions from NWS.

### Route 2: Driving Directions & Route Details (FastMCP stdio)
```text
Get driving directions and travel time from Richmond, VA to Blacksburg, VA.
```
*Expected Behavior*: `root_agent` delegates to `weather_and_routing_agent`, which determines start/end coordinates, calls `get_routing_directions`, and outputs distance, duration, and turn steps.

### Route 3: Git Repository Inspection (Pre-Existing mcp-server-git)
```text
Show me the recent git commit history and repository status for this project.
```
*Expected Behavior*: `root_agent` delegates to `git_repository_agent`, which invokes `git_log` or `git_status` via `mcp-server-git` and returns recent commit hashes, authors, and summaries.

### Route 4: Cross-Domain Multi-Agent Coordination
```text
What was our last git commit message, and what is the current weather forecast for Blacksburg, VA?
```
*Expected Behavior*: `root_agent` coordinates across both `git_repository_agent` (for git commit history) and `weather_and_routing_agent` (for live NWS forecast) to deliver a synthesized answer.

---

## Verification & Testing

Run all unit and integration tests:
```bash
.venv/bin/pytest tests/test_custom_mcp.py tests/test_mcp_agent.py tests/test_multi_agent_mcp.py tests/test_gcs_mcp.py -v
```
