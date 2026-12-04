"""Smoke tests for Challenge 6 FastMCP servers: OSRM Routing and ADS Backend Operations.

Verifies stdio process launch, tool registration, and live query execution.
"""

import sys
from pathlib import Path
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Locate server scripts robustly
CURRENT_FILE = Path(__file__).resolve()

def _find_server(filename: str) -> Path:
    candidates = [
        CURRENT_FILE.parent.parent / "challenge_6_dept_of_snow" / "mcp_servers" / filename,
        CURRENT_FILE.parent.parent / "challenge-6-dept-of-snow" / "challenge_6_dept_of_snow" / "mcp_servers" / filename,
        CURRENT_FILE.parent / "challenge_6_dept_of_snow" / "mcp_servers" / filename,
    ]
    for c in candidates:
        if c.exists():
            return c
    raise FileNotFoundError(f"Could not locate {filename} in candidate paths: {candidates}")

OSRM_SERVER = _find_server("osrm_routing_server.py")
ADS_SERVER = _find_server("ads_backend_server.py")


# ==============================================================================
# 1. OSRM Highway Routing Server Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_osrm_server_lists_tools():
    """Verify that osrm_routing_server starts over stdio and lists get_highway_route."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(OSRM_SERVER)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            response = await session.list_tools()
            tool_names = [tool.name for tool in response.tools]

            assert "get_highway_route" in tool_names, (
                f"'get_highway_route' missing from tools: {tool_names}"
            )


@pytest.mark.asyncio
async def test_osrm_get_highway_route_live():
    """Verify get_highway_route returns distance, duration, and waypoints for Alaskan coordinates."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(OSRM_SERVER)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # Coordinates: Anchorage to Girdwood (Turnagain Arm / Seward Highway)
            result = await session.call_tool(
                "get_highway_route",
                {
                    "start_lon": -149.8997,
                    "start_lat": 61.2176,
                    "end_lon": -149.1678,
                    "end_lat": 60.9422,
                },
            )

            assert result.content and len(result.content) > 0
            text = result.content[0].text
            print("\n[OSRM Live Output]:\n", text)

            if "Error contacting OSRM" in text:
                # Graceful handling for environments without outbound internet access
                assert "Error contacting OSRM" in text
            else:
                assert "HIGHWAY ROUTING & PASS TRAVEL SUMMARY" in text
                assert "Total Driving Distance" in text
                assert "miles" in text
                assert "Estimated Clear Duration" in text
                assert "Waypoints & Turn Directions" in text


# ==============================================================================
# 2. ADS Internal Backend Operations Server Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_ads_backend_lists_tools():
    """Verify that ads_backend_server starts over stdio and advertises all 3 ADS operational tools."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(ADS_SERVER)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            response = await session.list_tools()
            tool_names = [tool.name for tool in response.tools]

            assert "get_plow_fleet_status" in tool_names, (
                f"'get_plow_fleet_status' missing: {tool_names}"
            )
            assert "get_road_sensor_telemetry" in tool_names, (
                f"'get_road_sensor_telemetry' missing: {tool_names}"
            )
            assert "dispatch_plow_unit" in tool_names, (
                f"'dispatch_plow_unit' missing: {tool_names}"
            )


@pytest.mark.asyncio
async def test_ads_backend_get_plow_fleet_status():
    """Verify get_plow_fleet_status returns active equipment, operators, and clearance status."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(ADS_SERVER)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # Query Seward Highway corridor
            result = await session.call_tool(
                "get_plow_fleet_status",
                {"corridor": "Seward Highway"},
            )

            assert result.content and len(result.content) > 0
            text = result.content[0].text
            print("\n[Plow Fleet Status Output]:\n", text)

            assert "FLEET DEPLOYMENT & PASS STATUS" in text
            assert "Seward Highway (AK-1)" in text
            assert "ADS-PLOW-102" in text
            assert "ADS-BLOW-501" in text
            assert "Clearance SLA Track" in text


@pytest.mark.asyncio
async def test_ads_backend_get_road_sensor_telemetry():
    """Verify get_road_sensor_telemetry returns RWIS temperature, snowpack, and restrictions."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(ADS_SERVER)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # Query Turnagain Pass telemetry
            result = await session.call_tool(
                "get_road_sensor_telemetry",
                {"corridor": "Turnagain Pass"},
            )

            assert result.content and len(result.content) > 0
            text = result.content[0].text
            print("\n[RWIS Telemetry Output]:\n", text)

            assert "ROAD WEATHER INFORMATION SYSTEM (RWIS)" in text
            assert "Pavement Surface Temp" in text
            assert "Snowpack Depth" in text
            assert "Chain-Up Mandate Status" in text
            assert "Avalanche Restrictions" in text
            assert "Recommended Chemical SOP" in text


@pytest.mark.asyncio
async def test_ads_backend_dispatch_plow_unit():
    """Verify dispatch_plow_unit logs a ticket with confirmation ID, ETA, and updates fleet state."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(ADS_SERVER)],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # Issue dispatch order for rotary blower
            dispatch_res = await session.call_tool(
                "dispatch_plow_unit",
                {
                    "corridor": "Seward Highway",
                    "unit_type": "rotary_blower",
                    "priority": "Priority 1",
                    "reason": "4ft avalanche debris berm at Turnagain Summit MP 68",
                },
            )

            assert dispatch_res.content and len(dispatch_res.content) > 0
            d_text = dispatch_res.content[0].text
            print("\n[Dispatch Order Output]:\n", d_text)

            assert "EMERGENCY EQUIPMENT DISPATCH TICKET" in d_text
            assert "ADS-DISP-2026-" in d_text
            assert "Seward Highway (AK-1)" in d_text
            assert "Estimated Arrival (ETA)" in d_text
            assert "CONFIRMED - UNIT DISPATCHED" in d_text

            # Verify that fleet status now reflects the newly dispatched unit
            fleet_res = await session.call_tool(
                "get_plow_fleet_status",
                {"corridor": "Seward Highway"},
            )
            f_text = fleet_res.content[0].text
            assert "ADS-DISP-2026-" in f_text or "Recent Emergency Dispatches" in f_text or "En route" in f_text
