"""Smoke tests for the custom FastMCP weather and routing server."""

import sys
from pathlib import Path
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Locate the server script
REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_SCRIPT = REPO_ROOT / "challenge-3-mcp" / "mcp_server" / "server.py"


@pytest.mark.asyncio
async def test_mcp_server_lists_tools():
    """Verify that the FastMCP server starts over stdio and exposes expected tools."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            response = await session.list_tools()
            tool_names = [tool.name for tool in response.tools]

            assert "get_weather_forecast" in tool_names, (
                f"get_weather_forecast missing from tools: {tool_names}"
            )
            assert "get_routing_directions" in tool_names, (
                f"get_routing_directions missing from tools: {tool_names}"
            )


@pytest.mark.asyncio
async def test_mcp_get_weather_forecast_live():
    """Verify get_weather_forecast returns forecast data or graceful error when offline."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # Coordinates for Blacksburg/Christiansburg, VA
            result = await session.call_tool(
                "get_weather_forecast",
                {"latitude": 37.2296, "longitude": -80.4139},
            )

            assert result.content and len(result.content) > 0
            text = result.content[0].text
            print("\n[Weather Output]:\n", text)

            if "Error contacting NWS" in text:
                assert "Error contacting NWS" in text
            else:
                assert "Weather Forecast for (37.2296, -80.4139)" in text
                assert "Temperature:" in text
                assert "Wind:" in text


@pytest.mark.asyncio
async def test_mcp_get_routing_directions_live():
    """Verify get_routing_directions returns distance and turn steps or graceful error when offline."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            result = await session.call_tool(
                "get_routing_directions",
                {
                    "start_lon": -80.4139,
                    "start_lat": 37.2296,
                    "end_lon": -80.4089,
                    "end_lat": 37.2155,
                },
            )

            assert result.content and len(result.content) > 0
            text = result.content[0].text
            print("\n[Routing Output]:\n", text)

            if "Error contacting OSRM" in text:
                assert "Error contacting OSRM" in text
            else:
                assert "Routing Directions Summary:" in text
                assert "Total Distance:" in text
                assert "Estimated Travel Time:" in text


@pytest.mark.asyncio
async def test_mcp_weather_non_us_coordinates():
    """Verify that non-US coordinates are handled gracefully without raising exceptions."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # Coordinates for London, UK (outside NWS jurisdiction)
            result = await session.call_tool(
                "get_weather_forecast",
                {"latitude": 51.5074, "longitude": -0.1278},
            )

            assert result.content and len(result.content) > 0
            text = result.content[0].text
            assert (
                "only provides forecasts for locations within the United States" in text
                or "Error contacting NWS" in text
            )
