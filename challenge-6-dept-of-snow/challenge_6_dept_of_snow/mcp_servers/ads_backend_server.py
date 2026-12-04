"""FastMCP server simulating the Alaska Department of Snow (ADS) internal operational systems.

Exposes tools for querying plow fleet deployments, road weather sensor telemetry (RWIS),
and issuing simulated equipment dispatch tickets.
"""

import datetime
import random
from typing import Any, Dict, List
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("ADS-Internal-Operations-Server")

# In-memory operational database for Alaskan highway corridors
MOCK_CORRIDORS: Dict[str, Dict[str, Any]] = {
    "seward_highway": {
        "display_name": "Seward Highway (AK-1)",
        "key_pass": "Turnagain Pass (MP 57–75)",
        "mileposts": "MP 0.0 to MP 127.0",
        "emergency_tier": "Tier 2: Winter Storm Warning",
        "telemetry": {
            "pavement_surface_temp_f": 18.4,
            "pavement_surface_temp_c": -7.6,
            "air_temp_f": 16.0,
            "snowpack_depth_inches": 14.5,
            "snowfall_rate_in_hr": 1.2,
            "visibility_miles": 0.35,
            "wind_speed_mph": 32,
            "wind_gusts_mph": 46,
            "chain_up_mandate": "ENACTED (Mandatory for CMVs > 10,000 lbs)",
            "avalanche_restriction": (
                "ADVISORY: Turnagain Pass active slide hazard. "
                "Howitzer artillery shoot scheduled for 15:00 AKST."
            ),
            "recommended_treatment": "Magnesium Chloride (MgCl2) 30% Brine with friction sand",
        },
        "fleet": [
            {
                "unit_id": "ADS-PLOW-102",
                "type": "Class 8 Tandem Plow / Underbody Scraper",
                "callsign": "Turnagain-Lead-1",
                "milepost_assigned": "MP 55.0 to 75.0",
                "status": "Active Cyclic Plowing (Pass 2 in progress)",
                "operator": "J. Lindgren",
                "chemical_load": "MgCl2 Brine (600 gal remaining)",
                "speed_mph": 24,
            },
            {
                "unit_id": "ADS-SNDR-204",
                "type": "10-Yard Sander & Chemical Spreader",
                "callsign": "Girdwood-Sand-4",
                "milepost_assigned": "MP 75.0 to 95.0",
                "status": "Applying 5% Salt-Treated Sand Aggregate",
                "operator": "M. O'Connor",
                "chemical_load": "Treated Aggregate (4.5 tons remaining)",
                "speed_mph": 22,
            },
            {
                "unit_id": "ADS-BLOW-501",
                "type": "Kodiak Dual-Engine Heavy Rotary Snowblower (3,500 HP)",
                "callsign": "Rotary-Titan-1",
                "milepost_assigned": "MP 68.0 (Turnagain Summit)",
                "status": "Clearing roadside snow drift berms (> 4 ft)",
                "operator": "E. Vance",
                "convoy": "4-Vehicle Convoy with TMA Flank Protection",
                "speed_mph": 6,
            },
        ],
        "clearance_sla_status": "Priority 1 Corridor: Bare pavement target within 2.0 hrs of storm end",
    },
    "glenn_highway": {
        "display_name": "Glenn Highway (AK-1)",
        "key_pass": "Eureka Summit (MP 129)",
        "mileposts": "MP 0.0 to MP 189.0",
        "emergency_tier": "Tier 1: Winter Weather Advisory",
        "telemetry": {
            "pavement_surface_temp_f": 24.2,
            "pavement_surface_temp_c": -4.3,
            "air_temp_f": 22.0,
            "snowpack_depth_inches": 6.0,
            "snowfall_rate_in_hr": 0.4,
            "visibility_miles": 2.5,
            "wind_speed_mph": 14,
            "wind_gusts_mph": 20,
            "chain_up_mandate": "INACTIVE (Passable with all-season/studded tires)",
            "avalanche_restriction": "NONE (All chutes stable)",
            "recommended_treatment": "Sodium Chloride (NaCl) 23.3% Brine + Rock Salt",
        },
        "fleet": [
            {
                "unit_id": "ADS-PLOW-115",
                "type": "Class 8 Front/Wing Blade Plow",
                "callsign": "Palmer-Plow-2",
                "milepost_assigned": "MP 15.0 to 45.0",
                "status": "Pass 2 Completed - Bare Pavement Restored",
                "operator": "T. Erickson",
                "chemical_load": "Pre-wetted Rock Salt (2.0 tons remaining)",
                "speed_mph": 35,
            },
            {
                "unit_id": "ADS-SNDR-208",
                "type": "High-Capacity Brine Pre-treatment Tanker",
                "callsign": "MatSu-Brine-1",
                "milepost_assigned": "MP 45.0 to 80.0",
                "status": "Anti-icing Spray Run (35 gal/lane-mile)",
                "operator": "S. Davis",
                "chemical_load": "NaCl Brine (1,200 gal remaining)",
                "speed_mph": 30,
            },
        ],
        "clearance_sla_status": "Priority 1 Corridor: On track, bare pavement achieved MP 0–45",
    },
    "parks_highway": {
        "display_name": "Parks Highway (AK-3)",
        "key_pass": "Broad Pass (MP 201)",
        "mileposts": "MP 0.0 to MP 358.0",
        "emergency_tier": "Tier 2: Winter Storm Warning",
        "telemetry": {
            "pavement_surface_temp_f": -4.5,
            "pavement_surface_temp_c": -20.3,
            "air_temp_f": -8.0,
            "snowpack_depth_inches": 11.0,
            "snowfall_rate_in_hr": 0.8,
            "visibility_miles": 0.75,
            "wind_speed_mph": 28,
            "wind_gusts_mph": 48,
            "chain_up_mandate": "ENACTED (MP 180 to MP 230 across Broad Pass)",
            "avalanche_restriction": "MONITORED: Windy Creek chutes under surveillance",
            "recommended_treatment": "Sub-Zero Regime: Aggregate Friction Sand only (Melting Halted)",
        },
        "fleet": [
            {
                "unit_id": "ADS-PLOW-131",
                "type": "Heavy Duty Class 8 All-Wheel Drive Plow",
                "callsign": "Cantwell-Plow-1",
                "milepost_assigned": "MP 190.0 to 220.0",
                "status": "Mechanical Plowing (Pass 1 ongoing)",
                "operator": "K. Holmgren",
                "chemical_load": "None (Sub-zero friction aggregate only)",
                "speed_mph": 25,
            },
            {
                "unit_id": "ADS-GRDR-402",
                "type": "Caterpillar 16M Motor Grader (Serrated Ice Blade)",
                "callsign": "BroadPass-Blade-1",
                "milepost_assigned": "MP 198.0 to 205.0",
                "status": "Cutting sheet ice and hard-packed snowpack",
                "operator": "B. Johansen",
                "chemical_load": "N/A",
                "speed_mph": 12,
            },
        ],
        "clearance_sla_status": "Priority 1 Corridor: Passable condition maintained; sub-zero aggregate applied",
    },
    "richardson_highway": {
        "display_name": "Richardson Highway (AK-4)",
        "key_pass": "Thompson Pass (MP 19–42)",
        "mileposts": "MP 0.0 to MP 366.0",
        "emergency_tier": "Tier 3: Severe Blizzard / State of Emergency",
        "telemetry": {
            "pavement_surface_temp_f": 11.8,
            "pavement_surface_temp_c": -11.2,
            "air_temp_f": 8.0,
            "snowpack_depth_inches": 28.0,
            "snowfall_rate_in_hr": 1.8,
            "visibility_miles": 0.05,
            "wind_speed_mph": 45,
            "wind_gusts_mph": 65,
            "chain_up_mandate": "MANDATORY ALL COMMERCIAL & PASSENGER 4X4 (Gates locked)",
            "avalanche_restriction": (
                "HARD ROAD CLOSURE: Gates locked MP 18.0 & MP 43.0. "
                "Mile 22 Slide active. Artillery blast mission underway with AST roadblock."
            ),
            "recommended_treatment": "Post-blast rotary blower excavation; MgCl2 and traction aggregate",
        },
        "fleet": [
            {
                "unit_id": "ADS-BLOW-503",
                "type": "Oshkosh H-Series Extreme Rotary Blower (5,000 tons/hr)",
                "callsign": "Valdez-Avalanche-Lead",
                "milepost_assigned": "MP 18.5 (Staged at Thompson Gate)",
                "status": "Standby for Ordnance Clearance All-Clear",
                "operator": "C. MacIntyre",
                "convoy": "Staged with 2 Class 8 Loaders and AST Checkpoint",
                "speed_mph": 0,
            },
            {
                "unit_id": "ADS-PLOW-144",
                "type": "Class 8 Heavy V-Plow with Double Wing",
                "callsign": "Tsaina-Plow-2",
                "milepost_assigned": "MP 43.0 to 65.0",
                "status": "Escorting Emergency Fuel Tanker Convoy",
                "operator": "R. Sterling",
                "chemical_load": "Treated Sand (5.0 tons remaining)",
                "speed_mph": 18,
            },
        ],
        "clearance_sla_status": "Priority 1 Corridor: ROAD CLOSED for avalanche control. 4.0 hr debris clearance SLA upon all-clear.",
    },
}

# In-memory dispatch tickets registry
DISPATCH_REGISTRY: List[Dict[str, Any]] = []


def _resolve_corridor_key(corridor_query: str) -> str:
    """Fuzzy-matches corridor names to canonical dictionary keys."""
    q = corridor_query.lower().strip()
    if "seward" in q or "turnagain" in q:
        return "seward_highway"
    elif "glenn" in q or "palmer" in q or "eureka" in q:
        return "glenn_highway"
    elif "park" in q or "broad" in q or "denali" in q:
        return "parks_highway"
    elif "richardson" in q or "thompson" in q or "valdez" in q:
        return "richardson_highway"
    return ""


@mcp.tool()
async def get_plow_fleet_status(corridor: str) -> str:
    """Queries the Alaska Department of Snow internal fleet monitoring database.

    Args:
        corridor: Name of the highway corridor (e.g. 'Seward Highway', 'Turnagain Pass',
                  'Glenn Highway', 'Parks Highway', 'Richardson Highway', or 'all').

    Returns:
        Structured operational report listing active snowplows, sanders, rotary blowers,
        assigned mileposts, current pass status, and clearance SLA tracking.
    """
    q = corridor.lower().strip()

    if q in ("all", "statewide", "all corridors", "*"):
        target_keys = list(MOCK_CORRIDORS.keys())
    else:
        key = _resolve_corridor_key(q)
        if not key:
            corridor_list = ", ".join(c["display_name"] for c in MOCK_CORRIDORS.values())
            return (
                f"Unknown corridor '{corridor}'. "
                f"Available monitored corridors: {corridor_list}, or specify 'all'."
            )
        target_keys = [key]

    output_lines = [
        "================================================================================",
        " ALASKA DEPARTMENT OF SNOW (ADS) - FLEET DEPLOYMENT & PASS STATUS",
        "================================================================================",
    ]

    for key in target_keys:
        info = MOCK_CORRIDORS[key]
        output_lines.append(f"\n▶ CORRIDOR: {info['display_name']} [{info['key_pass']}]")
        output_lines.append(f"  • Extent & Mileposts : {info['mileposts']}")
        output_lines.append(f"  • Emergency Tier     : {info['emergency_tier']}")
        output_lines.append(f"  • Clearance SLA Track: {info['clearance_sla_status']}")
        output_lines.append("  • Active Fleet Units Deployed:")

        for unit in info["fleet"]:
            output_lines.append(
                f"    - [{unit['unit_id']}] {unit['type']} (Callsign: {unit['callsign']})\n"
                f"      Assigned: {unit['milepost_assigned']} | Speed: {unit['speed_mph']} mph\n"
                f"      Status: {unit['status']}\n"
                f"      Payload: {unit.get('chemical_load', 'N/A')} | Operator: {unit['operator']}"
            )

    # Check for recent dispatch tickets associated with this corridor
    relevant_tickets = [
        t for t in DISPATCH_REGISTRY
        if any(_resolve_corridor_key(t["corridor"]) == k for k in target_keys)
    ]
    if relevant_tickets:
        output_lines.append("\n• Recent Emergency Dispatches in Progress:")
        for t in relevant_tickets[-3:]:
            output_lines.append(
                f"  - Ticket {t['ticket_id']}: {t['unit_type']} dispatched to {t['corridor']} "
                f"[{t['priority']}] (ETA: {t['eta_minutes']} mins) - Reason: {t['reason']}"
            )

    output_lines.append("\n================================================================================")
    return "\n".join(output_lines)


@mcp.tool()
async def get_road_sensor_telemetry(corridor: str) -> str:
    """Queries the ADS Road Weather Information System (RWIS) environmental sensor network.

    Args:
        corridor: Highway corridor or mountain pass (e.g. 'Turnagain Pass', 'Seward Highway',
                  'Thompson Pass', 'Parks Highway', 'Glenn Highway').

    Returns:
        Live RWIS telemetry including pavement surface temperature (PST), air temperature,
        snowpack depth, wind speed, visibility, active avalanche restrictions, and CMV chain-up status.
    """
    key = _resolve_corridor_key(corridor)
    if not key:
        return (
            f"Sensor telemetry unavailable for '{corridor}'. "
            "Please specify a valid Alaskan corridor: Seward Highway, Glenn Highway, "
            "Parks Highway, or Richardson Highway."
        )

    info = MOCK_CORRIDORS[key]
    telem = info["telemetry"]

    output = [
        "================================================================================",
        f" ADS ROAD WEATHER INFORMATION SYSTEM (RWIS) - TELEMETRY REPORT",
        "================================================================================",
        f"• Station Location        : {info['display_name']} - {info['key_pass']}",
        f"• Operational Status      : {info['emergency_tier']}",
        f"• Pavement Surface Temp   : {telem['pavement_surface_temp_f']:.1f}°F ({telem['pavement_surface_temp_c']:.1f}°C)",
        f"• Ambient Air Temperature : {telem['air_temp_f']:.1f}°F",
        f"• Snowpack Depth          : {telem['snowpack_depth_inches']:.1f} inches",
        f"• Accumulation Rate       : {telem['snowfall_rate_in_hr']:.1f} in/hr",
        f"• Sightline Visibility    : {telem['visibility_miles']:.2f} miles",
        f"• Wind Conditions         : {telem['wind_speed_mph']} mph sustained (Gusts: {telem['wind_gusts_mph']} mph)",
        f"• Chain-Up Mandate Status : {telem['chain_up_mandate']}",
        f"• Avalanche Restrictions  : {telem['avalanche_restriction']}",
        f"• Recommended Chemical SOP: {telem['recommended_treatment']}",
        "================================================================================",
    ]
    return "\n".join(output)


@mcp.tool()
async def dispatch_plow_unit(
    corridor: str, unit_type: str, priority: str, reason: str
) -> str:
    """Issues an emergency equipment dispatch order to the ADS Regional Maintenance District.

    Args:
        corridor: Target corridor (e.g. 'Seward Highway', 'Thompson Pass', 'Parks Highway').
        unit_type: Equipment type: 'tandem_plow', 'sander_spreader', 'rotary_blower', or 'motor_grader'.
        priority: Priority rating: 'Priority 1', 'Priority 2', 'Priority 3', or 'Emergency Life-Safety'.
        reason: Operational rationale (e.g. 'Snowdrift >4ft blocking lane at MP 68', 'Avalanche debris removal').

    Returns:
        Official dispatch ticket with confirmation ID, assigned fleet unit ID, ETA, and routing orders.
    """
    key = _resolve_corridor_key(corridor)
    canonical_corridor = MOCK_CORRIDORS[key]["display_name"] if key else corridor

    ticket_num = random.randint(1000, 9999)
    ticket_id = f"ADS-DISP-2026-{ticket_num}"
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # Determine assigned unit prefix and ETA based on priority and type
    norm_type = unit_type.lower().replace(" ", "_").replace("-", "_")
    if "blower" in norm_type or "rotary" in norm_type:
        unit_assigned = f"ADS-BLOW-{random.randint(505, 520)}"
        unit_full_name = "Heavy Rotary Snowblower (Kodiak/Oshkosh Class)"
        eta_base = 25
    elif "grader" in norm_type:
        unit_assigned = f"ADS-GRDR-{random.randint(405, 415)}"
        unit_full_name = "Caterpillar Heavy Motor Grader (Serrated Blade)"
        eta_base = 35
    elif "sand" in norm_type or "spreader" in norm_type:
        unit_assigned = f"ADS-SNDR-{random.randint(210, 230)}"
        unit_full_name = "10-Yard Sander & Chemical Spreader"
        eta_base = 20
    else:
        unit_assigned = f"ADS-PLOW-{random.randint(150, 180)}"
        unit_full_name = "Class 8 Tandem Plow with Underbody Scraper"
        eta_base = 15

    # Priority modifier
    if "life" in priority.lower() or "safety" in priority.lower() or "1" in priority:
        eta_minutes = max(10, eta_base - 5)
        escort_required = "Alaska State Troopers (AST) Emergency Escort Assigned"
    else:
        eta_minutes = eta_base + 10
        escort_required = "Standard Flashing Amber Caution Escort"

    ticket = {
        "ticket_id": ticket_id,
        "timestamp": timestamp,
        "corridor": canonical_corridor,
        "unit_type": unit_full_name,
        "unit_assigned": unit_assigned,
        "priority": priority,
        "reason": reason,
        "eta_minutes": eta_minutes,
        "status": "DISPATCHED / EN ROUTE",
    }
    DISPATCH_REGISTRY.append(ticket)

    # Also register unit under active corridor fleet if key matched
    if key and key in MOCK_CORRIDORS:
        MOCK_CORRIDORS[key]["fleet"].append({
            "unit_id": unit_assigned,
            "type": unit_full_name,
            "callsign": f"Emergency-{unit_assigned}",
            "milepost_assigned": "En route to incident target",
            "status": f"Dispatched: {reason[:40]}...",
            "operator": "Duty Standby Operator",
            "chemical_load": "Standard Emergency Load",
            "speed_mph": 25,
        })

    confirmation = [
        "================================================================================",
        " ALASKA DEPARTMENT OF SNOW (ADS) - EMERGENCY EQUIPMENT DISPATCH TICKET",
        "================================================================================",
        f"• Confirmation Ticket ID : {ticket_id}",
        f"• Timestamp (UTC)        : {timestamp}",
        f"• Target Corridor        : {canonical_corridor}",
        f"• Equipment Assigned     : [{unit_assigned}] {unit_full_name}",
        f"• Operational Priority   : {priority}",
        f"• Dispatch Reason        : {reason}",
        f"• Estimated Arrival (ETA): {eta_minutes} minutes",
        f"• Escort Directive       : {escort_required}",
        f"• Ticket Status          : CONFIRMED - UNIT DISPATCHED",
        "================================================================================",
    ]
    return "\n".join(confirmation)


if __name__ == "__main__":
    mcp.run(transport="stdio")
