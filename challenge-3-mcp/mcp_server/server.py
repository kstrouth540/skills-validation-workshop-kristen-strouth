"""FastMCP server exposing weather forecast and driving directions tools over stdio."""

import asyncio
import random
import httpx
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("WeatherAndRoutingServer")

NWS_HEADERS = {
    "User-Agent": "(adk-mcp-weather-router/1.0, contact@example.com)",
    "Accept": "application/geo+json, application/json",
}


async def _fetch_with_retry(
    client: httpx.AsyncClient,
    url: str,
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    max_delay: float = 15.0,
) -> httpx.Response:
    """Fetches a URL with automatic retries for HTTP 429 (Too Many Requests) and 503 (Unavailable).

    Supports 'Retry-After' header parsing and exponential backoff with jitter.
    """
    delay = initial_delay
    for attempt in range(max_retries + 1):
        resp = await client.get(url)
        if resp.status_code in (429, 503) and attempt < max_retries:
            retry_after = resp.headers.get("Retry-After")
            if retry_after and retry_after.isdigit():
                wait_time = float(retry_after)
            else:
                # Add full jitter (0.8x to 1.2x)
                wait_time = min(delay * (0.8 + 0.4 * random.random()), max_delay)
            await asyncio.sleep(wait_time)
            delay *= backoff_factor
            continue
        return resp
    return resp


@mcp.tool()
async def get_weather_forecast(latitude: float, longitude: float) -> str:
    """Queries the National Weather Service (NWS) API for a concise weather forecast.

    Args:
        latitude: Geographic latitude (float, e.g. 37.2296).
        longitude: Geographic longitude (float, e.g. -80.4139).

    Returns:
        A concise summary of upcoming forecast periods or an informative error message.
    """
    async with httpx.AsyncClient(headers=NWS_HEADERS, timeout=15.0) as client:
        # Step 1: Query the NWS points endpoint to find grid and forecast URL
        points_url = f"https://api.weather.gov/points/{latitude:.4f},{longitude:.4f}"
        try:
            points_resp = await _fetch_with_retry(client, points_url)
            if points_resp.status_code == 404:
                return (
                    f"Weather forecast unavailable for coordinates ({latitude}, {longitude}). "
                    "Note: The National Weather Service (NWS) only provides forecasts for "
                    "locations within the United States and US territories."
                )
            points_resp.raise_for_status()
            points_data = points_resp.json()
        except httpx.HTTPStatusError as e:
            return f"NWS points service error (HTTP {e.response.status_code}): {e.response.text}"
        except Exception as e:
            return f"Error contacting NWS points service: {str(e)}"

        # Step 2: Extract the forecast URL and fetch forecast periods
        properties = points_data.get("properties", {})
        forecast_url = properties.get("forecast")
        if not forecast_url:
            return f"No forecast URL returned by NWS for coordinates ({latitude}, {longitude})."

        try:
            forecast_resp = await _fetch_with_retry(client, forecast_url)
            forecast_resp.raise_for_status()
            forecast_data = forecast_resp.json()
        except httpx.HTTPStatusError as e:
            return f"NWS forecast service error (HTTP {e.response.status_code}): {e.response.text}"
        except Exception as e:
            return f"Error fetching NWS forecast: {str(e)}"

        periods = forecast_data.get("properties", {}).get("periods", [])
        if not periods:
            return f"No forecast periods available for coordinates ({latitude}, {longitude})."

        # Format upcoming forecast periods concisely
        lines = [f"Weather Forecast for ({latitude}, {longitude}):"]
        # Include up to the first 4 periods (e.g., Today, Tonight, Tomorrow, Tomorrow Night)
        for period in periods[:4]:
            name = period.get("name", "Forecast Period")
            temp = period.get("temperature", "N/A")
            unit = period.get("temperatureUnit", "F")
            wind_speed = period.get("windSpeed", "N/A")
            wind_dir = period.get("windDirection", "")
            detailed = period.get("detailedForecast", "No details provided.")

            lines.append(f"\n### {name}")
            lines.append(f"- Temperature: {temp}°{unit}")
            lines.append(f"- Wind: {wind_speed} {wind_dir}".strip())
            lines.append(f"- Detailed Forecast: {detailed}")

        return "\n".join(lines)


@mcp.tool()
async def get_routing_directions(
    start_lon: float, start_lat: float, end_lon: float, end_lat: float
) -> str:
    """Queries the public OSRM API for driving directions between two coordinates.

    Note: Coordinates must be in longitude, latitude order.

    Args:
        start_lon: Departure longitude (e.g. -80.4139).
        start_lat: Departure latitude (e.g. 37.2296).
        end_lon: Destination longitude (e.g. -80.4089).
        end_lat: Destination latitude (e.g. 37.2155).

    Returns:
        Total distance (miles & km), estimated duration (minutes), and step-by-step turn directions.
    """
    osrm_url = (
        f"http://router.project-osrm.org/route/v1/driving/"
        f"{start_lon},{start_lat};{end_lon},{end_lat}?overview=false&steps=true"
    )

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            resp = await _fetch_with_retry(client, osrm_url)
            resp.raise_for_status()
            data = resp.json()
        except httpx.HTTPStatusError as e:
            return f"OSRM routing error (HTTP {e.response.status_code}): {e.response.text}"
        except Exception as e:
            return f"Error contacting OSRM service: {str(e)}"

    if data.get("code") != "Ok" or not data.get("routes"):
        msg = data.get("message", "No route found between coordinates.")
        return f"Unable to calculate route: {msg}"

    route = data["routes"][0]
    total_meters = route.get("distance", 0.0)
    total_seconds = route.get("duration", 0.0)

    dist_miles = total_meters * 0.000621371
    dist_km = total_meters / 1000.0
    duration_mins = total_seconds / 60.0

    output = [
        "Routing Directions Summary:",
        f"- Total Distance: {dist_miles:.2f} miles ({dist_km:.2f} km)",
        f"- Estimated Travel Time: {duration_mins:.1f} minutes",
        "",
        "Step-by-step Turn Directions:",
    ]

    legs = route.get("legs", [])
    step_num = 1
    for leg in legs:
        for step in leg.get("steps", []):
            maneuver = step.get("maneuver", {})
            m_type = maneuver.get("type", "maneuver").replace("_", " ").title()
            modifier = maneuver.get("modifier", "")
            modifier_str = f" {modifier}" if modifier else ""
            road_name = step.get("name") or "road"
            step_meters = step.get("distance", 0.0)
            step_miles = step_meters * 0.000621371

            if m_type.lower() == "depart":
                instruction = f"Depart on {road_name}"
            elif m_type.lower() == "arrive":
                instruction = f"Arrive at destination on {road_name}"
            else:
                instruction = f"{m_type}{modifier_str} onto {road_name}"

            if step_meters > 0:
                instruction += f" and continue for {step_miles:.2f} mi ({step_meters:.0f} m)"

            output.append(f"{step_num}. {instruction}")
            step_num += 1

    return "\n".join(output)


if __name__ == "__main__":
    mcp.run(transport="stdio")
