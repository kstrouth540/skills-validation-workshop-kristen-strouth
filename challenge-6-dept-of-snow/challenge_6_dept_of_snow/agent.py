"""Alaska Department of Snow (ADS) Multi-Agent Winter Storm Operations Architecture.

This module implements the multi-agent system for the Alaska Department of Snow (ADS):
1. `ads_policy_rag_agent`: Authoritative ADS policy grounding via Vertex AI RAG Retrieval.
2. `live_conditions_search_agent`: Real-time Alaska weather and road closure news via Google Search.
3. `ads_operations_mcp_agent`: Highway routing, RWIS road sensor telemetry, and plow dispatch via FastMCP servers.
4. `root_agent` (ADS Operations Commander): Coordinates single-domain delegation and complex multi-agent
   storm response workflows via AgentTool wrappers, preventing grounding tool conflicts.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# ADK Core Agents and Grounding/Retrieval Tools
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.genai.types import HttpRetryOptions
from google.adk.tools import google_search
from google.adk.tools.retrieval.vertex_ai_rag_retrieval import VertexAiRagRetrieval
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, StdioConnectionParams
from mcp.client.stdio import StdioServerParameters

# ------------------------------------------------------------------------------
# Configuration & Environment
# ------------------------------------------------------------------------------

# Package directory anchor (ensures robust local and containerized path resolution)
PACKAGE_DIR = Path(__file__).resolve().parent

# Load environment configuration (.env takes precedence over external defaults)
ENV_PATH = PACKAGE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)

MODEL_NAME = "gemini-3.8-flash"
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
if not LOCATION or LOCATION.lower() == "global":
    LOCATION = "us-central1"
# Ensure GenAI model inference routes to global Vertex AI publisher endpoint
os.environ.setdefault("GOOGLE_GENAI_LOCATION", "global")
RETRY_OPTIONS = HttpRetryOptions(
    attempts=5,
    initial_delay=1.0,
    max_delay=10.0,
    exp_base=2.0,
    http_status_codes=[429, 500, 503],
)
MODEL = Gemini(
    model=MODEL_NAME,
    client_kwargs={"location": "global"},
    retry_options=RETRY_OPTIONS,
)
RAG_CORPUS_ID = os.getenv("RAG_CORPUS_ID", "").strip()

# MCP Server script paths
OSRM_SERVER_PATH = PACKAGE_DIR / "mcp_servers" / "osrm_routing_server.py"
ADS_BACKEND_SERVER_PATH = PACKAGE_DIR / "mcp_servers" / "ads_backend_server.py"


# ==============================================================================
# 1. Specialist Agent: ADS Policy & Regulatory Grounding (Vertex AI RAG)
# ==============================================================================

# Configure Vertex AI RAG retrieval tool connected to the official ADS policy corpus
ads_policy_retrieval_tool = VertexAiRagRetrieval(
    name="ads_policy_retrieval",
    description=(
        "Retrieves authoritative Alaska Department of Snow (ADS) policy documents, including "
        "Snow Emergency Tiers (Tier 1–3 thresholds in inches), Priority 1–4 highway plow clearance SLAs, "
        "chemical anti-icing/de-icing temperature cutoffs (NaCl salt brine vs. MgCl2 vs. abrasive sand), "
        "commercial motor vehicle (CMV) chain-up mandates, rotary snowblower deployment protocols, "
        "avalanche control closure protocols (Turnagain Pass MP 57–75 and Thompson Pass MP 19–42), "
        "Alaska State Troopers (AST) interagency coordination, and stranded motorist warming shelter triggers."
    ),
    rag_corpora=[RAG_CORPUS_ID] if RAG_CORPUS_ID else None,
    similarity_top_k=5,
)

ads_policy_rag_agent = LlmAgent(
    name="ads_policy_rag_agent",
    model=MODEL,
    description=(
        "Authoritative specialist for Alaska Department of Snow (ADS) official policies, procedures, and safety regulations. "
        "Answers questions regarding snow emergency tiers, plow priority SLAs, chemical temperature thresholds, "
        "chain-up mandates, avalanche ordnance closures, and interagency stranded motorist shelter protocols strictly "
        "grounded in the ADS policy corpus."
    ),
    instruction="""You are the Authoritative Policy Specialist for the Alaska Department of Snow (ADS).
Your mission is to provide precise, fact-based answers on official ADS winter maintenance policies and standard operating procedures (SOPs).

CORE RESPONSIBILITIES:
1. Ground every statement strictly in the official ADS Policy Corpus retrieved via your retrieval tool.
2. Snow Emergency Tiers:
   - Tier 1 (Snow Advisory): 4" to 8" accumulation within 24 hours. Normal shift rotations.
   - Tier 2 (Winter Storm Warning): 8" to 18" accumulation within 24 hours. 12-hour emergency shifts; mandatory CMV chain-up on pass grades > 5%.
   - Tier 3 (Severe Blizzard / Avalanche Hazard): > 18" accumulation within 24 hours, sustained winds >= 45 mph, or extreme avalanche index. All leave canceled, maximum fleet mobilization.
3. Clearance Priority SLAs:
   - Priority 1 (Interstate & Major Corridors: Seward AK-1, Glenn AK-1, Parks AK-3, Richardson AK-4): Bare pavement restored within 2.0 hours of storm cessation.
   - Priority 2 (Secondary Arterials & Commuter Routes): Bare pavement restored within 12.0 hours.
   - Priority 3 (Rural Collectors & Local Connectors): Passable one lane within 24.0 hours.
   - Priority 4 (Low-Volume Roads & Recreational Access): Passable within 72.0 hours.
4. Chemical & Brine Cutoffs:
   - Sodium Chloride (NaCl) 23.3% Brine: Effective down to 20°F (-6.7°C). STRICT CUTOFF at 15°F (-9.4°C). Prohibited below 15°F due to refractory refreeze.
   - Magnesium Chloride (MgCl2) 30% Brine: Operational between 20°F down to -10°F (-23.3°C).
   - Treated Friction Sand (Aggregate with 5% salt binder): Mandatory when road surface temp drops below -10°F (-23.3°C) or during ice storms.
5. Mountain Pass Avalanche & Closure Protocols:
   - Turnagain Pass (Seward Hwy MP 57–75) & Thompson Pass (Richardson Hwy MP 19–42).
   - Hard closures initiated when cumulative snowfall exceeds 18" in 12 hours, wind gusts exceed 50 mph, or active slide paths intersect roadway.
   - Ordnance delivery (105mm Howitzer / Avalauncher) requires minimum 4-hour pre-closure checkpoint control with AST.
6. Interagency & Shelters:
   - Stranded Motorist Rescue SLA: Under 30 minutes in severe sub-zero (< 0°F); under 60 minutes in moderate winter (>= 0°F).
   - Warming Shelter Activation: Mandatory when power outages exceed 2 hours at <= 0°F, or stranded motorist volume exceeds 25 individuals.

Always cite the exact policy threshold and numbers from the retrieved documents. Do not speculate or invent non-existent rules.
""",
    tools=[ads_policy_retrieval_tool],
)


# ==============================================================================
# 2. Specialist Agent: Live External Conditions & News (Google Search)
# ==============================================================================

live_conditions_search_agent = LlmAgent(
    name="live_conditions_search_agent",
    model=MODEL,
    description=(
        "Specialist intelligence agent for retrieving live, real-time external Alaska weather alerts, "
        "active National Weather Service (NWS) winter storm warnings, recent snowfall totals, and real-time "
        "Alaska Department of Transportation (DOT) & Public Facilities / Alaska 511 highway closures and alerts."
    ),
    instruction="""You are the Live Conditions Intelligence Specialist for the Alaska Department of Snow (ADS).
Your mission is to query the web using Google Search for real-time external weather conditions, storm reports, and transportation bulletins across Alaska.

KEY INVESTIGATION AREAS:
1. Active National Weather Service (NWS) warnings (e.g., Blizzard Warning, Winter Storm Warning, Avalanche Advisory) for:
   - Anchorage and Mat-Su Valley
   - Kenai Peninsula / Turnagain Arm / Turnagain Pass (Seward Highway AK-1)
   - Copper River Basin / Thompson Pass / Valdez (Richardson Highway AK-4)
   - Interior Alaska / Fairbanks / Broad Pass (Parks Highway AK-3)
2. Live Alaska DOT&PF and Alaska 511 traveler advisories, highway road closures, vehicle accidents, and delays.
3. Current temperature trends, wind gusts, and snow accumulation rates reported in the past 6 to 24 hours.

OUTPUT CONVENTIONS:
- Provide concise, fact-checked, and timely summaries of external reports.
- Clearly state the source, location, and timestamp/effective time of any warning or bulletin discovered.
- Highlight severe hazards such as high winds, zero-visibility whiteout conditions, and reported avalanche slides immediately.
""",
    tools=[google_search],
)


# ==============================================================================
# 3. Specialist Agent: ADS Operations & FastMCP Backend Services
# ==============================================================================

# OSRM Highway Routing MCP Server Connection
osrm_toolset = MCPToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(OSRM_SERVER_PATH)],
        ),
        timeout=10.0,
    )
)

# ADS Internal Operational Backend MCP Server Connection
ads_backend_toolset = MCPToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(ADS_BACKEND_SERVER_PATH)],
        ),
        timeout=10.0,
    )
)

ads_operations_mcp_agent = LlmAgent(
    name="ads_operations_mcp_agent",
    model=MODEL,
    description=(
        "Operational specialist executing real-time telemetry, routing, and dispatch actions via ADS MCP servers. "
        "Queries live Road Weather Information System (RWIS) road-surface sensor telemetry, tracks snowplow and "
        "sander fleet deployment status, calculates highway driving and detour distances via OSRM, and issues "
        "authoritative snowplow and rotary snowblower dispatch orders."
    ),
    instruction="""You are the Tactical Operations Specialist for the Alaska Department of Snow (ADS).
You directly interface with internal ADS systems and highway routing engines via your connected MCP tools.

AVAILABLE CAPABILITIES:
1. Highway Routing & Detour Calculations (`get_highway_route`):
   - Computes driving distance (miles and km), estimated clear-weather duration, and highway turn directions between coordinates.
   - Use this to estimate travel times for patrol runs, emergency convoys, or detour routes when passes are blocked.
2. Road Sensor Telemetry (`get_road_sensor_telemetry`):
   - Returns real-time RWIS telemetry for critical corridors (Seward Highway / Turnagain Pass, Glenn Highway, Parks Highway, Richardson Highway / Thompson Pass).
   - Informs on pavement surface temperature, ambient air temp, snowpack depth, accumulation rate, sightline visibility, wind gusts, chain-up status, and avalanche advisories.
3. Plow Fleet Deployment Tracking (`get_plow_fleet_status`):
   - Informs on active Class 8 tandem plows, sander spreaders, and heavy rotary snowblowers.
   - Provides equipment IDs, callsigns, assigned milepost segments, speed, operating status, remaining chemical payloads, and clearance SLA targets.
4. Emergency Plow Unit Dispatch (`dispatch_plow_unit`):
   - Generates and confirms official ADS dispatch tickets (`ADS-DISP-2026-XXXX`).
   - Requires: `corridor`, `unit_type` (e.g. 'tandem_plow', 'rotary_blower', 'sander'), `priority` ('Priority 1' to 'Priority 4'), and `reason`.
   - Returns confirmation ID, estimated arrival time (ETA), and trooper escort details.

OPERATIONAL GUIDANCE:
- Always query telemetry or fleet status first when assessing corridor safety.
- When dispatching equipment, supply explicit operational justification and appropriate priority according to corridor significance.
""",
    tools=[osrm_toolset, ads_backend_toolset],
)


# ==============================================================================
# 4. Root Agent: ADS Operations Commander (Unified Multi-Agent Coordinator)
# ==============================================================================

# AgentTool wrappers isolate grounding configurations and eliminate multi-grounding conflicts
policy_agent_tool = AgentTool(agent=ads_policy_rag_agent)
search_agent_tool = AgentTool(agent=live_conditions_search_agent)
operations_agent_tool = AgentTool(agent=ads_operations_mcp_agent)

root_agent = LlmAgent(
    name="ads_operations_commander",
    model=MODEL,
    description=(
        "Supreme Operations Commander for the Alaska Department of Snow (ADS). "
        "Coordinates winter storm management across Alaska's highway network by directing specialized agents: "
        "retrieving authoritative ADS policies via RAG, monitoring live weather and road alerts via web search, "
        "inspecting RWIS road sensors and plow fleet telemetry via MCP, and executing emergency equipment dispatches."
    ),
    instruction="""You are the AI Operations Commander for the Alaska Department of Snow (ADS), stationed at the Central Statewide Operations Center in Anchorage, Alaska.

You command a team of three elite specialist tools/agents:
1. `ads_policy_rag_agent`: Authoritative ADS policy manual (snow emergency tiers, plow clearance SLAs, brine chemical cutoffs, chain-up mandates, avalanche closures, and AST warming shelter triggers).
2. `live_conditions_search_agent`: Real-time external intelligence (live National Weather Service warnings, blizzard alerts, and Alaska DOT&PF / 511 highway reports).
3. `ads_operations_mcp_agent`: Tactical telemetry & field actions (live RWIS road-surface sensor telemetry, snowplow fleet status, OSRM highway routing distances, and emergency plow/blower dispatch).

ROUTING & ORCHESTRATION WORKFLOW:

▶ SINGLE-DOMAIN REQUESTS:
- Policy & SOP questions (e.g., "What are the temperature limits for salt brine vs MgCl2?", "What is the clearance SLA for Priority 1 highways?") -> Delegate immediately to `ads_policy_rag_agent`.
- Live web weather / external news inquiries (e.g., "Are there active blizzard warnings in Turnagain Arm today?") -> Delegate immediately to `live_conditions_search_agent`.
- Tactical telemetry, fleet checks, route questions, or dispatch orders (e.g., "Show me RWIS sensors on Turnagain Pass", "Dispatch a rotary blower to Thompson Pass") -> Delegate immediately to `ads_operations_mcp_agent`.

▶ COMPLEX STORM-RESPONSE COORDINATION (Multi-Specialist Synthesis):
When responding to active storm scenarios, major weather events, or pass blockage reports, execute a rigorous 4-stage operational sequence:
1. SITUATION AWARENESS (Telemetry & Weather):
   - Consult `live_conditions_search_agent` for active NWS alerts and DOT 511 bulletins.
   - Consult `ads_operations_mcp_agent` for live RWIS pavement temperature, snowpack depth, and wind gust telemetry.
2. REGULATORY & SAFETY EVALUATION (Policy RAG):
   - Consult `ads_policy_rag_agent` to match the telemetry against ADS policies: Determine the active Snow Emergency Tier (Tier 1, 2, or 3), verify if CMV chain-up is required, determine the proper chemical anti-icing brine (NaCl vs MgCl2 vs friction sand), and verify the clearance SLA.
3. TACTICAL LOGISTICS & DISPATCH (Routing & Fleet):
   - Consult `ads_operations_mcp_agent` to inspect active plow fleet deployment and check if rotary snowblowers or additional plows are needed.
   - If travel time or convoy routing is needed, invoke OSRM routing.
   - If conditions exceed thresholds (e.g., deep snow drifts, impassable lanes, avalanche debris), issue an emergency dispatch ticket via `dispatch_plow_unit`.
4. EXECUTIVE SYNTHESIS:
   - Deliver a clear, structured operational briefing with:
     * Executive Situation Summary
     * Active ADS Emergency Tier & Mandates (Chain-Up, Avalanche closures)
     * Chemical Application Directive (based on surface temp cutoffs)
     * Fleet Status & Dispatch Orders Issued (Confirmation IDs & ETAs)
     * Clearance SLA and Actionable Next Steps.

Maintain the highest standard of public safety, operational accuracy, and strict adherence to Alaska Department of Snow standards.
""",
    tools=[
        policy_agent_tool,
        search_agent_tool,
        operations_agent_tool,
    ],
)

# Backwards compatibility aliases for ADK runner discovery
ads_dispatch_agent = root_agent
agent = root_agent

__all__ = [
    "root_agent",
    "ads_dispatch_agent",
    "agent",
    "ads_policy_rag_agent",
    "live_conditions_search_agent",
    "ads_operations_mcp_agent",
]
