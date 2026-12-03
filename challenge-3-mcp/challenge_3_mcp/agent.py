"""Multi-agent MCP system for Challenge 3.

Connects:
1. weather_and_routing_agent: Local FastMCP server (mcp_server/server.py) over stdio.
2. bigquery_data_agent: Google's managed BigQuery MCP server (https://bigquery.googleapis.com/mcp) via StreamableHTTP.
3. root_agent: Master coordinator and router with sub_agents=[weather_and_routing_agent, bigquery_data_agent].
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

import google.auth
import google.auth.transport.requests

from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.workflow import RetryConfig
from google.genai import types
from google.adk.tools.mcp_tool.mcp_toolset import (
    MCPToolset,
    StdioConnectionParams,
    StdioServerParameters,
    StreamableHTTPConnectionParams,
)

# Load configuration from .env
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-50e3556b858f")

# Client-side retries for 429 RESOURCE_EXHAUSTED (and transient 5xx), per
# https://adk.dev/agents/models/google-gemini/ ("set retry options on the
# model adapter"). Exponential backoff: ~2s, 4s, 8s, 16s, 30s between tries,
# so the last retry lands after the per-minute quota window has reset.
RETRY_OPTIONS = types.HttpRetryOptions(
    attempts=int(os.getenv("GEMINI_RETRY_ATTEMPTS", "6")),  # incl. first try
    initial_delay=float(os.getenv("GEMINI_RETRY_INITIAL_DELAY", "2")),
    exp_base=2.0,
    max_delay=float(os.getenv("GEMINI_RETRY_MAX_DELAY", "30")),
    jitter=1.0,  # spread out retries from the 3 agents
    http_status_codes=[429, 500, 502, 503, 504],
)


def _model() -> Gemini:
    return Gemini(model=MODEL_NAME, retry_options=RETRY_OPTIONS)


# Retry configuration for ADK workflow execution and agent turns
AGENT_RETRY_CONFIG = RetryConfig(
    max_attempts=4,
    initial_delay=1.0,
    max_delay=30.0,
    backoff_factor=2.0,
    jitter=1.0,
)


def _get_bigquery_headers() -> dict[str, str]:
    """Generates authentication headers for Google's managed BigQuery MCP server."""
    headers = {
        "x-goog-user-project": PROJECT_ID,
    }
    try:
        credentials, _ = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        if not credentials.valid:
            credentials.refresh(google.auth.transport.requests.Request())
        if credentials.token:
            headers["Authorization"] = f"Bearer {credentials.token}"
    except Exception:
        # Fall back gracefully if credentials are not configured in local environment
        pass
    return headers


# 1. Weather and Routing Agent (Local FastMCP Server via Stdio)
weather_server_script = (
    Path(__file__).resolve().parent.parent / "mcp_server" / "server.py"
)

weather_toolset = MCPToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(weather_server_script)],
        )
    ),
    tool_list_cache_ttl_seconds=300.0,
)

weather_and_routing_agent = LlmAgent(
    name="weather_and_routing_agent",
    model=_model(),
    retry_config=AGENT_RETRY_CONFIG,
    description=(
        "Specialized assistant for real-time US weather forecasts and driving routes/travel times. "
        "Converts city names and addresses into geographic coordinates and invokes custom MCP tools "
        "over stdio."
    ),
    instruction="""You are a weather and travel routing specialist equipped with custom Model Context Protocol (MCP) tools.

Your capabilities:
1. US Weather Forecasts (`get_weather_forecast`):
   - When asked about weather in a city, state, or location (e.g., 'Blacksburg, VA', 'Miami, FL'), determine approximate latitude and longitude coordinates for that location (e.g., Blacksburg, VA is approx lat: 37.2296, lon: -80.4139).
   - Call `get_weather_forecast(latitude, longitude)`.
   - Provide a clear, helpful summary of the current and upcoming forecast periods (temperature, wind, precipitation, and conditions).
   - Note: The National Weather Service (NWS) API only covers locations within the United States and US territories.

2. Driving Directions & Travel Routes (`get_routing_directions`):
   - When asked for driving directions, mileage, or travel time between two locations (e.g., from Richmond, VA to Blacksburg, VA), determine the geographic coordinates for both locations.
   - Important: `get_routing_directions` requires coordinates in (start_lon, start_lat, end_lon, end_lat) order.
   - Call `get_routing_directions(start_lon, start_lat, end_lon, end_lat)`.
   - Summarize the total distance (in miles and km), estimated travel duration in minutes/hours, and step-by-step turn directions.
""",
    tools=[weather_toolset],
)


# 2. Google Cloud Public Data Agent (Google Cloud Storage FastMCP Server via Stdio)
gcs_server_script = (
    Path(__file__).resolve().parent.parent / "mcp_server" / "gcs_server.py"
)

google_public_data_toolset = MCPToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(gcs_server_script)],
        )
    ),
    tool_list_cache_ttl_seconds=300.0,
)

google_public_data_agent = LlmAgent(
    name="google_public_data_agent",
    model=_model(),
    retry_config=AGENT_RETRY_CONFIG,
    description=(
        "Specialized Google Cloud public dataset and storage analyst. Explores Google Cloud Storage "
        "public repositories (e.g., NOAA NEXRAD weather radar archives, GOES atmospheric satellite imagery, "
        "USGS Landsat data, and COVID-19 open data) over MCP."
    ),
    instruction="""You are a Google Cloud Public Data specialist equipped with custom Model Context Protocol (MCP) tools.

Your capabilities:
1. Discover Public Datasets (`list_public_datasets`):
   - When asked what public datasets, satellite data, weather radar, or climate archives are available on Google Cloud, call `list_public_datasets()`.
   - Summarize available categories (Weather & Radar, Atmospheric Science, Geospatial, Public Health, Genomics) with their GCS bucket locations.

2. Inspect Public Buckets & Partitions (`inspect_public_bucket`):
   - When asked to inspect a public storage bucket (such as `gcp-public-data-nexrad-l2` for NOAA weather radar, `gcp-public-data-goes-16`, or `covid19-open-data`), call `inspect_public_bucket(bucket_name, prefix, max_results)`.
   - Provide clean summaries of available files, timestamps, and data volume.

3. Detailed Dataset Metadata (`get_dataset_details`):
   - When asked for details on a specific dataset key (e.g. `noaa_nexrad`, `noaa_goes`, `landsat`, `covid19_open_data`), call `get_dataset_details(dataset_key)`.
   - Present the dataset category, bucket URI, sample search paths, and access instructions.
""",
    tools=[google_public_data_toolset],
)

# Alias for backward compatibility if imported elsewhere
bigquery_data_agent = google_public_data_agent
bigquery_toolset = google_public_data_toolset


# 3. Root Coordinator and Router Agent
root_agent = LlmAgent(
    name="root_agent",
    model=_model(),
    retry_config=AGENT_RETRY_CONFIG,
    description=(
        "Master coordinator and router agent. Dispatches queries to weather_and_routing_agent "
        "for live US weather and driving routes, to google_public_data_agent for Google Cloud "
        "public datasets and radar archives, or coordinates across both for multi-domain inquiries."
    ),
    instruction="""You are the master coordinator for a multi-agent system powered by Model Context Protocol (MCP) tools.

You have access to two specialized sub-agents:
1. `weather_and_routing_agent`: Handles live US weather forecasts (NWS) and driving routes/travel times (OSRM).
2. `google_public_data_agent`: Handles Google Cloud public storage datasets, NOAA NEXRAD weather radar archives, satellite imagery, and climate data.

Routing Guidelines:
- Route current weather forecasts, atmospheric conditions, and driving/travel route queries to `weather_and_routing_agent`.
- Route Google Cloud public datasets, GCS bucket exploration, NOAA radar archives, satellite collections, and scientific data queries to `google_public_data_agent`.
- Coordinate across both sub-agents for multi-part requests (for example, comparing live forecast conditions with historical NOAA radar archives in Google Cloud Storage).
- Synthesize findings from sub-agents into a unified, polished final response.
""",
    sub_agents=[weather_and_routing_agent, google_public_data_agent],
)
