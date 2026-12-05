"""Multi-agent MCP system for Challenge 3.

Connects:
1. weather_and_routing_agent: Local FastMCP server (mcp_server/server.py) over stdio.
2. git_repository_agent: Official pre-built Model Context Protocol server (mcp-server-git) over stdio.
3. root_agent: Master coordinator and router with sub_agents=[weather_and_routing_agent, git_repository_agent].
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.workflow import RetryConfig
from google.genai import types
from google.adk.tools.mcp_tool.mcp_toolset import (
    MCPToolset,
    StdioConnectionParams,
    StdioServerParameters,
)

# Load configuration from .env
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-03-7c7fe831ef70")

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


# 2. Pre-Existing Third-Party MCP Server: Git Repository Agent (mcp-server-git)
# Uses the official reference MCP server authored and distributed by the Model Context Protocol
# organization (github.com/modelcontextprotocol/servers), completely pre-built and running over stdio.
REPO_ROOT = Path(__file__).resolve().parent.parent.parent

git_mcp_toolset = MCPToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="/Users/kristen.strouth/.local/bin/uv",
            args=[
                "run",
                "--with",
                "mcp-server-git",
                "python",
                "-m",
                "mcp_server_git",
                "--repository",
                str(REPO_ROOT),
            ],
        )
    ),
    tool_list_cache_ttl_seconds=300.0,
)

git_repository_agent = LlmAgent(
    name="git_repository_agent",
    model=_model(),
    retry_config=AGENT_RETRY_CONFIG,
    description=(
        "Specialized Git repository analyst. Utilizes an existing, pre-built third-party Model "
        "Context Protocol (MCP) server (mcp-server-git by the Model Context Protocol organization) "
        "to inspect git commit history, examine repository status, read commit diffs, and list branches."
    ),
    instruction=f"""You are a Git repository specialist powered by the official pre-built Model Context Protocol server (mcp-server-git).

Your default repository path is '{REPO_ROOT}'. Whenever calling tools that require a `repo_path` argument, use '{REPO_ROOT}' unless the user explicitly specifies another directory.

Your capabilities:
1. Examine Repository Status (`git_status`):
   - When asked about current repository status, untracked files, modified files, or working tree state, call `git_status(repo_path='{REPO_ROOT}')`.
2. Inspect Commit History (`git_log`):
   - When asked about recent commits, git history, or author updates, call `git_log(repo_path='{REPO_ROOT}', max_count=5)`.
   - Provide clean summaries including commit hash, author, date, and commit message.
3. Show Commit Details & Diffs (`git_show`, `git_diff`):
   - When asked to inspect a specific revision or recent changes, call `git_show(repo_path='{REPO_ROOT}', revision='HEAD')` or `git_diff(repo_path='{REPO_ROOT}')`.
4. Branch Management (`git_branch`):
   - When asked to list branches or check current branch name, call `git_branch(repo_path='{REPO_ROOT}')`.
""",
    tools=[git_mcp_toolset],
)

# Aliases for backward compatibility if referenced elsewhere
bigquery_data_agent = git_repository_agent
bigquery_toolset = git_mcp_toolset
google_public_data_agent = git_repository_agent
google_public_data_toolset = git_mcp_toolset


# 3. Root Coordinator and Router Agent
root_agent = LlmAgent(
    name="root_agent",
    model=_model(),
    retry_config=AGENT_RETRY_CONFIG,
    description=(
        "Master coordinator and router agent. Dispatches queries to weather_and_routing_agent "
        "for live US weather and driving routes, to git_repository_agent for repository status, "
        "commit logs, and git analytics via the pre-built mcp-server-git, or coordinates across both."
    ),
    instruction="""You are the master coordinator for a multi-agent system powered by Model Context Protocol (MCP) tools.

You have access to two specialized sub-agents:
1. `weather_and_routing_agent`: Handles live US weather forecasts (NWS) and driving routes/travel times (OSRM) via a custom FastMCP server.
2. `git_repository_agent`: Handles Git commit history, repository status, commit diffs, and branch inspection via the pre-built, third-party mcp-server-git.

Routing Guidelines:
- Route current weather forecasts, atmospheric conditions, and driving/travel route queries to `weather_and_routing_agent`.
- Route git history, recent commits, repository status, code branch info, and commit details to `git_repository_agent`.
- Coordinate across both sub-agents for multi-part requests (for example, reporting the latest git commit and checking the local weather forecast).
- Synthesize findings from sub-agents into a unified, polished final response.
""",
    sub_agents=[weather_and_routing_agent, git_repository_agent],
)
