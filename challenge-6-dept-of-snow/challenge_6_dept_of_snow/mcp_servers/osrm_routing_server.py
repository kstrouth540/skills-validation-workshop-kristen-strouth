"""FastMCP server exposing highway routing directions via public OSRM API over stdio."""

import asyncio
import random
import httpx
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("OSRM-Highway-Routing-Server")

OSRM_HEADERS = {
    "User-Agent": "ADS-Highway-Operations-Router/1.0 (contact@ads.alaska.gov)",
    "Accept": "application/json",
}


async def _fetch_with_retry(
    client: httpx.AsyncClient,
    url: str,
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    max_delay: float = 10.0,
) -> httpx.Response:
    """Fetch URL with exponential backoff and jitter for transient errors (429/503)."""
    delay = initial_delay
    for attempt in range(max_retries + 1):
        resp = await client.get(url, headers=OSRM_HEADERS)
        if resp.status_code in (429, 503) and attempt < max_retries:
            retry_after = resp.headers.get("Retry-After")
            if retry_after and retry_after.isdigit():
                wait_time = float(retry_after)
            else:
                wait_time = min(delay * (0.8 + 0.4 * random.random()), max_delay)
            await asyncio.sleep(wait_time)
            delay *= backoff_factor
            continue
        return resp
    return resp


@mcp.tool()
async def get_highway_route(
    start_lon: float, start_lat: float, end_lon: float, end_lat: float
) -> str:
    """Queries the public OSRM API for driving directions between two coordinate points.

    Note: Coordinates must be in (longitude, latitude) order.

    Args:
        start_lon: Departure longitude (e.g. -149.8997 for Anchorage).
        start_lat: Departure latitude (e.g. 61.2176 for Anchorage).
        end_lon: Destination longitude (e.g. -149.1678 for Girdwood).
        end_lat: Destination latitude (e.g. 60.9422 for Girdwood).

    Returns:
        Driving distance (miles and km), estimated clear-weather duration,
        and major highway waypoints/turns.
    """
    osrm_url = (
        f"http://router.project-osrm.org/route/v1/driving/"
        f"{start_lon},{start_lat};{end_lon},{end_lat}?overview=false&steps=true"
    )

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            resp = await _fetch_with_retry(client, osrm_url)
            resp.raise_for_status()
            data = resp.json()
        except httpx.HTTPStatusError as e:
            return (
                f"OSRM routing service returned error (HTTP {e.response.status_code}): "
                f"{e.response.text}"
            )
        except Exception as e:
            return f"Error contacting OSRM routing service: {str(e)}"

    if data.get("code") != "Ok" or not data.get("routes"):
        msg = data.get("message", "No route found between coordinates.")
        return f"Unable to calculate route: {msg}"

    route = data["routes"][0]
    total_meters = float(route.get("distance", 0.0))
    total_seconds = float(route.get("duration", 0.0))

    dist_miles = total_meters * 0.000621371
    dist_km = total_meters / 1000.0

    duration_hours = int(total_seconds // 3600)
    duration_mins = (total_seconds % 3600) / 60.0

    if duration_hours > 0:
        duration_str = f"{duration_hours} hr {duration_mins:.1f} mins ({total_seconds / 60.0:.1f} total mins)"
    else:
        duration_str = f"{duration_mins:.1f} minutes"

    output_lines = [
        "================================================================================",
        " HIGHWAY ROUTING & PASS TRAVEL SUMMARY (OSRM Clear-Weather Baseline)",
        "================================================================================",
        f"• Origin Coordinates       : ({start_lat:.4f}, {start_lon:.4f})",
        f"• Destination Coordinates  : ({end_lat:.4f}, {end_lon:.4f})",
        f"• Total Driving Distance   : {dist_miles:.2f} miles ({dist_km:.2f} km)",
        f"• Estimated Clear Duration : {duration_str}",
        "",
        "Major Highway Waypoints & Turn Directions:",
    ]

    legs = route.get("legs", [])
    step_num = 1
    for leg in legs:
        for step in leg.get("steps", []):
            maneuver = step.get("maneuver", {})
            m_type = maneuver.get("type", "maneuver").replace("_", " ").title()
            modifier = maneuver.get("modifier", "")
            modifier_str = f" {modifier}" if modifier else ""
            road_name = step.get("name") or "Connecting Roadway"
            step_meters = float(step.get("distance", 0.0))
            step_miles = step_meters * 0.000621371

            if m_type.lower() == "depart":
                instruction = f"Depart on {road_name}"
            elif m_type.lower() == "arrive":
                instruction = f"Arrive at destination on {road_name}"
            else:
                instruction = f"{m_type}{modifier_str} onto {road_name}"

            if step_meters > 0:
                instruction += f" [continue for {step_miles:.2f} mi / {step_meters:.0f} m]"

            output_lines.append(f"  {step_num:2d}. {instruction}")
            step_num += 1

    output_lines.append("================================================================================")
    return "\n".join(output_lines)


if __name__ == "__main__":
    mcp.run(transport="stdio")
