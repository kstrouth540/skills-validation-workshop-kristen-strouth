# Challenge 3: Multi-Agent MCP System (Weather, Routing & BigQuery)

This project implements a multi-agent system powered by the **Model Context Protocol (MCP)** using **Google Agent Development Kit (ADK)** and `gemini-3.8-flash`.

The system coordinates specialized agents that connect to two distinct MCP servers across different transport layers:
1. **Local Custom FastMCP Server (`mcp_server/server.py`)** over **stdio transport**.
2. **Google Managed BigQuery MCP Server (`https://bigquery.googleapis.com/mcp`)** over **Streamable HTTP transport**.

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
|     weather_and_routing_agent     |           |        bigquery_data_agent        |
|             (LlmAgent)            |           |            (LlmAgent)             |
+-----------------+-----------------+           +-----------------+-----------------+
                  |                                               |
                  | (StdioConnectionParams)                       | (StreamableHTTPConnectionParams)
                  v                                               v
   +------------------------------+                +------------------------------+
   |  Local FastMCP Server        |                | Google Managed BigQuery MCP  |
   |  (mcp_server/server.py)      |                | (bigquery.googleapis.com/mcp)|
   +--------------+---------------+                +------------------------------+
                  |                                               |
      +-----------+-----------+                      +------------+------------+
      |                       |                      |            |            |
      v                       v                      v            v            v
[get_weather_forecast]  [get_routing_directions] [list_dataset_ids] [get_table_info] [execute_sql_readonly]
  (api.weather.gov)       (project-osrm.org)       (BigQuery Datasets & Public Data Tables)
```

---

## MCP Servers & Tool Specifications

### 1. Local Custom FastMCP Server (`mcp_server/server.py`)
- **Transport**: `stdio` (launched as a subprocess via Python `sys.executable`).
- **Framework**: `mcp.server.fastmcp.FastMCP` (`mcp` library).
- **Available Tools**:
  - `get_weather_forecast(latitude: float, longitude: float) -> str`:
    - Queries the National Weather Service (NWS) API (`https://api.weather.gov/points/{lat},{lon}`).
    - Returns a summary of upcoming forecast periods (temperature, wind, precipitation, and conditions).
    - Gracefully handles non-US coordinates and HTTP errors.
  - `get_routing_directions(start_lon: float, start_lat: float, end_lon: float, end_lat: float) -> str`:
    - Queries the public OSRM routing engine (`http://router.project-osrm.org/route/v1/driving/...`).
    - Returns total distance in miles/km, estimated travel duration in minutes, and step-by-step turn directions.

### 2. Google Managed BigQuery MCP Server
- **Endpoint**: `https://bigquery.googleapis.com/mcp`
- **Transport**: `Streamable HTTP` (`StreamableHTTPConnectionParams`).
- **Authentication**:
  - OAuth 2.0 Bearer Token obtained dynamically via `google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])`.
  - Billing / User project header: `x-goog-user-project: <GOOGLE_CLOUD_PROJECT>`.
- **Available Tools**:
  - `list_dataset_ids`: Lists datasets within a project (e.g. `bigquery-public-data` or project datasets).
  - `get_dataset_info`: Inspects dataset metadata and location.
  - `list_table_ids`: Lists tables within a dataset.
  - `get_table_info`: Inspects table schemas, column data types, and partitions.
  - `execute_sql_readonly`: Executes read-only GoogleSQL analytics queries.
  - `execute_sql`: Executes GoogleSQL statements.
  - `get_job` / `get_query_results` / `cancel_job`: Manages asynchronous BigQuery jobs.

---

## Agents Implementation

Defined in `challenge_3_mcp/agent.py`:

| Agent | Type | Tools / MCP Connection | Role & Responsibilities |
|---|---|---|---|
| `root_agent` | `LlmAgent` | `sub_agents=[weather_and_routing_agent, bigquery_data_agent]` | Master coordinator and router. Analyzes user intent and dispatches queries to the appropriate specialist agent or coordinates multi-part requests. |
| `weather_and_routing_agent` | `LlmAgent` | `MCPToolset` (Stdio: `mcp_server/server.py`) | Real-time weather and travel specialist. Converts location names into geographic coordinates and invokes `get_weather_forecast` or `get_routing_directions`. |
| `bigquery_data_agent` | `LlmAgent` | `MCPToolset` (Streamable HTTP: `https://bigquery.googleapis.com/mcp`) | BigQuery data analyst. Inspects dataset schemas and executes safe SQL queries across project datasets and `bigquery-public-data`. |

---

## Sample Prompts to Test Each Route

### Route 1: Live US Weather Forecast (FastMCP stdio)
```text
What is the upcoming weather forecast for Blacksburg, VA?
```
*Expected Behavior*: `root_agent` delegates to `weather_and_routing_agent`, which converts Blacksburg, VA to `(37.2296, -80.4139)`, calls `get_weather_forecast`, and summarizes the temperature and upcoming conditions from NWS.

### Route 2: Driving Directions & Travel Duration (FastMCP stdio)
```text
Give me driving directions and estimated travel time from Richmond, VA to Blacksburg, VA.
```
*Expected Behavior*: `root_agent` delegates to `weather_and_routing_agent`, which converts coordinates for Richmond `(-77.4360, 37.5407)` and Blacksburg `(-80.4139, 37.2296)`, calls `get_routing_directions`, and outputs distance (miles/km), duration (minutes), and turn maneuvers.

### Route 3: BigQuery Dataset Schema & SQL Analytics (Managed MCP Streamable HTTP)
```text
Inspect the public datasets available in bigquery-public-data and show me tables in the NOAA GSOD weather dataset.
```
*Expected Behavior*: `root_agent` delegates to `bigquery_data_agent`, which invokes `list_dataset_ids` or `get_table_info` against `bigquery.googleapis.com/mcp` and returns dataset schemas and table names.

### Route 4: Cross-Domain Multi-Agent Coordination
```text
What is the current weather forecast for Blacksburg, VA, and how does it compare to historical NOAA weather records in BigQuery?
```
*Expected Behavior*: `root_agent` coordinates across both `weather_and_routing_agent` (for live NWS forecast) and `bigquery_data_agent` (for historical BigQuery NOAA tables) to deliver a synthesized answer.

---

## Verification & Testing

### Running Integration Tests
Run pytest in `.venv`:
```bash
# Run multi-agent MCP integration tests
.venv/bin/pytest tests/test_multi_agent_mcp.py -v

# Run MCP server smoke tests
.venv/bin/pytest tests/test_custom_mcp.py -v

# Run the complete test suite across all challenges
.venv/bin/pytest tests/ -v
```

---

## Interactive Testing via ADK Web UI

To test the agents interactively in your web browser:

1. Launch the ADK web development server from the repository root:
   ```bash
   .venv/bin/adk web
   ```
2. Open your browser and navigate to:
   ```
   http://127.0.0.1:8000
   ```
3. In the UI dropdown, select **`challenge_3_mcp`** (or `root_agent`) to interact directly with the multi-agent system.
