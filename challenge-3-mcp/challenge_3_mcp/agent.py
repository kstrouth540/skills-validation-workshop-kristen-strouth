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
from google.adk.tools.mcp_tool.mcp_toolset import (
    MCPToolset,
    StdioConnectionParams,
    StdioServerParameters,
    StreamableHTTPConnectionParams,
)

# Load configuration from .env
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

MODEL_NAME = "gemini-3.8-flash"
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-50e3556b858f")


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
    )
)

weather_and_routing_agent = LlmAgent(
    name="weather_and_routing_agent",
    model=MODEL_NAME,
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


# 2. BigQuery Data Agent (Google Managed MCP Server via StreamableHTTP)
bigquery_toolset = MCPToolset(
    connection_params=StreamableHTTPConnectionParams(
        url="https://bigquery.googleapis.com/mcp",
        headers=_get_bigquery_headers(),
    ),
    header_provider=lambda ctx: _get_bigquery_headers(),
)

bigquery_data_agent = LlmAgent(
    name="bigquery_data_agent",
    model=MODEL_NAME,
    description=(
        "Specialized Google Cloud BigQuery data analyst. Connects to Google's managed BigQuery MCP "
        "server to inspect dataset schemas, list tables, and execute SQL analytics queries."
    ),
    instruction="""You are a BigQuery data analyst connected to Google's managed BigQuery MCP server.

Guidelines:
1. Dataset & Schema Exploration:
   - Always inspect table schemas before writing or executing SQL queries to understand column names, data types, and partition fields.
   - If no project-specific dataset is provided by the user, utilize public datasets under `bigquery-public-data` (e.g., `bigquery-public-data.noaa_gsod` for historical weather records, `bigquery-public-data.usa_names`, etc.).
2. Safe SQL Execution:
   - Formulate clean GoogleSQL queries.
   - Use `LIMIT` clauses where appropriate to manage query size and cost.
   - Verify table names and schemas to prevent query syntax errors.
3. Presenting Results:
   - Format query outputs into structured tables or concise bullet points with key insights.
""",
    tools=[bigquery_toolset],
)


# 3. Root Coordinator and Router Agent
root_agent = LlmAgent(
    name="root_agent",
    model=MODEL_NAME,
    description=(
        "Master coordinator and router agent. Dispatches queries to weather_and_routing_agent "
        "for live weather and driving directions, to bigquery_data_agent for database analytics "
        "and SQL queries, or coordinates across both for multi-part questions."
    ),
    instruction="""You are the master coordinator for a multi-agent system powered by Model Context Protocol (MCP) tools.

You have access to two specialized sub-agents:
1. `weather_and_routing_agent`: Handles live US weather forecasts (NWS) and driving routes/travel times (OSRM).
2. `bigquery_data_agent`: Handles BigQuery analytics, dataset schema exploration, and GoogleSQL queries against project and public datasets (such as `bigquery-public-data`).

Routing Guidelines:
- Route current weather forecasts, atmospheric conditions, and driving/travel route queries to `weather_and_routing_agent`.
- Route database queries, SQL analytics, historical data exploration, and BigQuery questions to `bigquery_data_agent`.
- Coordinate across both sub-agents for multi-part requests (for example, comparing historical weather records in BigQuery NOAA datasets with current forecast conditions from the weather tool).
- Synthesize findings from sub-agents into a unified, polished final response.
""",
    sub_agents=[weather_and_routing_agent, bigquery_data_agent],
)
