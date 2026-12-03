# Challenge 3: Multi-Agent MCP System (Weather, Routing & GCS Public Data)

This project implements a multi-agent system powered by the **Model Context Protocol (MCP)** using **Google Agent Development Kit (ADK)** and `gemini-3.5-flash`.

The system coordinates specialized sub-agents connected to two distinct Model Context Protocol (MCP) servers:
1. **Local Custom FastMCP Server (`mcp_server/server.py`)**: Provides live US weather forecasts (NWS) and driving directions (OSRM) over **stdio transport**.
2. **Google Cloud Storage (GCS) Public Datasets FastMCP Server (`mcp_server/gcs_server.py`)**: Provides out-of-the-box access to Google Cloud public data repositories (NOAA NEXRAD weather radar archives, GOES satellite imagery, USGS Landsat, and public health datasets) over **stdio transport**, using Google Application Default Credentials / anonymous public bucket access without requiring user-supplied data or incurring quota exhaustion.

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
|     weather_and_routing_agent     |           |     google_public_data_agent      |
|             (LlmAgent)            |           |             (LlmAgent)            |
+-----------------+-----------------+           +-----------------+-----------------+
                  |                                               |
                  | (StdioConnectionParams)                       | (StdioConnectionParams)
                  v                                               v
   +------------------------------+                +------------------------------+
   |  Local Weather FastMCP Server|                |  GCS Public Data FastMCP     |
   |  (mcp_server/server.py)      |                |  (mcp_server/gcs_server.py)  |
   +--------------+---------------+                +--------------+---------------+
                  |                                               |
      +-----------+-----------+                      +------------+------------+
      |                       |                      |            |            |
      v                       v                      v            v            v
[get_weather_forecast]  [get_routing_directions] [list_public_datasets] [inspect_public_bucket] [get_dataset_details]
  (api.weather.gov)       (project-osrm.org)       (gs://gcp-public-data-*) (gcs storage API)  (Dataset catalog)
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

### 2. Google Cloud Storage (GCS) Public Datasets FastMCP Server (`mcp_server/gcs_server.py`)
- **Transport**: `stdio` (launched as a subprocess via Python `sys.executable`).
- **Framework**: `mcp.server.fastmcp.FastMCP`.
- **Authentication**: Uses Google Cloud Client Libraries (`google-cloud-storage`) with Application Default Credentials (ADC) or anonymous public bucket access.
- **Available Tools**:
  - `list_public_datasets() -> str`:
    - Catalog of featured Google Cloud public repositories (NOAA NEXRAD weather radar, GOES satellites, Landsat imagery, COVID-19 open data).
  - `inspect_public_bucket(bucket_name: str, prefix: str = "", max_results: int = 15) -> str`:
    - Lists files, object prefixes, size (MB/GB), and modification timestamps for public GCS storage buckets.
  - `get_dataset_details(dataset_key: str) -> str`:
    - Returns detailed metadata, bucket structure, and sample query paths for specified dataset keys (`noaa_nexrad`, `noaa_goes`, `landsat`, `covid19_open_data`).

---

## Agents Implementation

Defined in `challenge_3_mcp/agent.py`:

| Agent | Type | Tools / MCP Connection | Role & Responsibilities |
|---|---|---|---|
| `root_agent` | `LlmAgent` | `sub_agents=[weather_and_routing_agent, google_public_data_agent]` | Master coordinator and router. Analyzes user intent and dispatches queries to the appropriate specialist agent or coordinates multi-part requests across live weather and historical GCS datasets. |
| `weather_and_routing_agent` | `LlmAgent` | `MCPToolset` (Stdio: `mcp_server/server.py`) | Real-time weather and travel specialist. Converts location names into geographic coordinates and invokes `get_weather_forecast` or `get_routing_directions`. |
| `google_public_data_agent` | `LlmAgent` | `MCPToolset` (Stdio: `mcp_server/gcs_server.py`) | Google Cloud public dataset analyst. Explores public GCS repositories (NOAA weather radar archives, satellite imagery, scientific datasets) over MCP. |

*(Note: `bigquery_data_agent` is aliased to `google_public_data_agent` for full backward compatibility).*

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

### Route 3: Google Cloud Public Dataset Exploration (FastMCP stdio)
```text
Inspect public datasets and weather radar archives available in Google Cloud Storage.
```
*Expected Behavior*: `root_agent` delegates to `google_public_data_agent`, which invokes `list_public_datasets` or `inspect_public_bucket` to summarize public GCS buckets (NOAA NEXRAD weather radar, GOES satellite imagery, etc.).

---

## Verification & Testing

Run all unit and integration tests:
```bash
.venv/bin/pytest tests/test_gcs_mcp.py tests/test_mcp_agent.py tests/test_multi_agent_mcp.py -v
```
