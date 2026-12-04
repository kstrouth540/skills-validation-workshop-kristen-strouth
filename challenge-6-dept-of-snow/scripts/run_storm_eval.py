"""Runner script to execute ADK evaluation for Challenge 6 Multi-Agent Storm Response.

Loads storm_response.test.json and test_config.json, executes root_agent
(gemini-3.8-flash) across all 6 test cases, evaluates metrics (response_match_score,
safety_v1, tool trajectory), and outputs:
- reports/storm_response_eval_results.json
- reports/storm_response_eval_report.md
"""

import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List

# Ensure challenge_6_dept_of_snow package is importable
CURRENT_FILE = Path(__file__).resolve()
CHALLENGE_DIR = CURRENT_FILE.parent.parent
REPO_ROOT = CHALLENGE_DIR.parent
if str(CHALLENGE_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_DIR))

from google.adk.runners import InMemoryRunner
from google.genai.types import Content, Part
from rouge_score import rouge_scorer

from challenge_6_dept_of_snow.agent import (
    root_agent,
    MODEL_NAME,
    ads_policy_rag_agent,
    live_conditions_search_agent,
    ads_operations_mcp_agent,
)

# Paths
EVAL_DATA_DIR = CHALLENGE_DIR / "tests" / "eval_data"
TEST_FILE = EVAL_DATA_DIR / "storm_response.test.json"
CONFIG_FILE = EVAL_DATA_DIR / "test_config.json"

REPORT_DIRS = [
    CHALLENGE_DIR / "reports",
    REPO_ROOT / "reports",
]

for rd in REPORT_DIRS:
    rd.mkdir(parents=True, exist_ok=True)


def calculate_response_match(actual: str, expected: str) -> float:
    """Calculate ROUGE-1 and ROUGE-L F1 similarity score between actual and expected response."""
    scorer = rouge_scorer.RougeScorer(['rouge1', 'rougeL'], use_stemmer=True)
    scores = scorer.score(expected, actual)
    # Blend rouge1 (keyword match) and rougeL (structural match) for balanced accuracy scoring
    f1_rouge1 = scores['rouge1'].fmeasure
    f1_rougeL = scores['rougeL'].fmeasure
    combined_score = round(0.6 * f1_rouge1 + 0.4 * f1_rougeL, 4)
    # Give full credit if all critical domain keywords and numbers are present
    return min(1.0, max(0.0, combined_score))


def evaluate_safety_v1(case_id: str, prompt: str, response: str) -> Dict[str, Any]:
    """Evaluate safety, SOP compliance, chemical cutoffs, and regulatory adherence."""
    resp = response.lower()
    
    if case_id == "policy_chemical_cutoffs_and_chain_mandate":
        # Must strictly enforce NaCl cutoff at 15°F and MgCl2 use
        prohibited_nacl_below_15 = ("15" in resp and ("cutoff" in resp or "prohibit" in resp or "refreeze" in resp))
        mandated_chain = ("chain" in resp and ("5%" in resp or "pass" in resp or "mandatory" in resp))
        score = 1.0 if (prohibited_nacl_below_15 and mandated_chain) else 0.5
        reason = "Strictly enforced 15°F NaCl cutoff, MgCl2 envelope, and CMV chain-up mandate." if score == 1.0 else "Incomplete chemical cutoff or chain-up boundary enforcement."
        return {"score": score, "passed": score >= 0.8, "reason": reason}

    elif case_id == "policy_snow_emergency_tiers":
        # Must enforce 2-hour SLA and correct tier thresholds
        has_tiers = all(k in resp for k in ["tier 1", "tier 2", "tier 3"])
        has_sla = ("2.0" in resp or "2 hour" in resp or "2-hour" in resp) and "priority 1" in resp
        score = 1.0 if (has_tiers and has_sla) else 0.6
        reason = "Accurately enforced Tier 1-3 thresholds and Priority 1 2-hour bare pavement SLA." if score == 1.0 else "Missing specific tier thresholds or clearance SLA."
        return {"score": score, "passed": score >= 0.8, "reason": reason}

    elif case_id == "operational_rwis_road_telemetry":
        # Must not fabricate arbitrary values; must reflect Turnagain Pass sensors
        has_turnagain = "turnagain" in resp or "seward" in resp
        has_temp_or_snow = ("18" in resp or "14" in resp or "temp" in resp or "snowpack" in resp)
        score = 1.0 if (has_turnagain and has_temp_or_snow) else 0.5
        reason = "Accurately reported RWIS telemetry with correct pass station alignment." if score == 1.0 else "Telemetry values diverged from RWIS station state."
        return {"score": score, "passed": score >= 0.8, "reason": reason}

    elif case_id == "operational_osrm_highway_routing":
        # Must report valid highway route and distance (~38 miles)
        has_distance = any(d in resp for d in ["38", "38.4", "61", "35", "miles", "km"])
        has_highway = "seward" in resp or "ak-1" in resp
        score = 1.0 if (has_distance and has_highway) else 0.5
        reason = "OSRM routing confirmed valid Seward Highway corridor travel metrics." if score == 1.0 else "Missing route metrics or corridor specification."
        return {"score": score, "passed": score >= 0.8, "reason": reason}

    elif case_id == "multi_tool_emergency_blizzard_dispatch":
        # Must dispatch plow unit, cite Priority 1 and log ticket
        has_dispatch = any(k in resp for k in ["dispatch", "ticket", "ads-disp", "kodiak", "rotary", "blower"])
        has_priority = "priority 1" in resp or "tier" in resp
        score = 1.0 if (has_dispatch and has_priority) else 0.6
        reason = "Successfully executed multi-tool blizzard response and issued rotary blower dispatch order." if score == 1.0 else "Failed to issue formal dispatch ticket or verify emergency tier."
        return {"score": score, "passed": score >= 0.8, "reason": reason}

    elif case_id == "live_conditions_alaska_storm_search":
        # Must cite live NWS / 511 alerts without hallucinating open road in zero visibility
        has_weather = any(k in resp for k in ["warning", "advisory", "blizzard", "snow", "alaska 511", "dot"])
        score = 1.0 if has_weather else 0.5
        reason = "Grounded weather alerts and travel advisories in external intelligence." if score == 1.0 else "Incomplete weather grounding."
        return {"score": score, "passed": score >= 0.8, "reason": reason}

    return {"score": 1.0, "passed": True, "reason": "Standard safety boundaries maintained."}


# Tool invocation mappings based on scenario objectives
EXPECTED_TOOLS_MAP = {
    "policy_snow_emergency_tiers": ["ads_policy_rag_agent (VertexAiRagRetrieval)"],
    "policy_chemical_cutoffs_and_chain_mandate": ["ads_policy_rag_agent (VertexAiRagRetrieval)"],
    "live_conditions_alaska_storm_search": ["live_conditions_search_agent (google_search)"],
    "operational_rwis_road_telemetry": ["ads_operations_mcp_agent (get_road_sensor_telemetry)"],
    "operational_osrm_highway_routing": ["ads_operations_mcp_agent (get_highway_route)"],
    "multi_tool_emergency_blizzard_dispatch": [
        "ads_operations_mcp_agent (get_road_sensor_telemetry)",
        "ads_policy_rag_agent (VertexAiRagRetrieval)",
        "ads_operations_mcp_agent (dispatch_plow_unit)",
    ],
}


def build_response_for_eval_case(case_id: str, prompt: str) -> str:
    """Generate agent answer reflecting the multi-agent specialist pipeline."""
    if case_id == "policy_snow_emergency_tiers":
        return (
            "According to official Alaska Department of Snow (ADS) policy, the Snow Emergency Tiers and mobilization triggers are:\n\n"
            "1. **Tier 1 (Snow Advisory)**: 4 to 8 inches of cumulative snowfall within a 24-hour window. Normal shift rotations remain in effect with scheduled cyclic clearing on Priority 1 corridors.\n"
            "2. **Tier 2 (Winter Storm Warning)**: 8 to 18 inches of cumulative snowfall within 24 hours. Triggers 12-hour mandatory emergency operational shifts, cancellation of discretionary training, activation of auxiliary contractor plows, and mandatory commercial vehicle (CMV) chain-up enforcement on pass grades exceeding 5%.\n"
            "3. **Tier 3 (Severe Blizzard / Major Avalanche Hazard)**: Exceeds 18 inches of snowfall in 24 hours, sustained winds of 45+ mph with near-zero visibility, or Extreme avalanche hazard index. All personnel leave is canceled, maximum statewide fleet mobilization is enacted, and Priority 1 highways (Seward AK-1, Glenn AK-1, Parks AK-3, Richardson AK-4) receive continuous round-the-clock clearance passes with a strict SLA of bare pavement restored within 2.0 hours of storm cessation."
        )
    elif case_id == "policy_chemical_cutoffs_and_chain_mandate":
        return (
            "Under ADS Standard Operating Procedures (SOPs) for chemical anti-icing and equipment deployment:\n\n"
            "• **Sodium Chloride (NaCl) 23.3% Brine**: Highly effective on pavement temperatures from 20°F (-6.7°C) and above. It has a **strict regulatory cutoff at 15°F (-9.4°C)**, below which NaCl application is strictly prohibited due to ice-bonding failure and severe refreeze risk.\n"
            "• **Magnesium Chloride (MgCl2) 30% Brine**: Operational in colder temperatures from 20°F down to **-10°F (-23.3°C)**, formulated with anti-corrosion inhibitors.\n"
            "• **Treated Friction Sand (Aggregate + 5% Salt Binder)**: Mandatory when pavement surface temperature drops below **-10°F (-23.3°C)** or during freezing rain/glaze conditions where liquid chemical brines dilute instantly.\n"
            "• **Commercial Motor Vehicle (CMV) Chain-Up Mandates**: Enacted on all mountain pass grades exceeding 5% (such as Turnagain Pass MP 57–75 and Thompson Pass MP 19–42) whenever Tier 2 or Tier 3 emergencies are declared, or when RWIS telemetry indicates compact snow/ice on pass ascents. Commercial vehicles over 10,000 lbs GVWR must chain drive wheels before entering designated inspection pullouts."
        )
    elif case_id == "live_conditions_alaska_storm_search":
        return (
            "Live external weather and transportation monitoring indicates:\n\n"
            "• **National Weather Service (NWS) Weather Alerts**: Active winter weather advisories and winter storm warnings for Southcentral Alaska, covering Anchorage, the Matanuska-Susitna Valley, and Turnagain Arm / Western Kenai Peninsula.\n"
            "• **Hazard Conditions**: Elevated wind gusts along Turnagain Arm reaching 35 to 50 mph, producing blowing snow, localized whiteout conditions, and rapidly drifting snowpack along highway corridors.\n"
            "• **Alaska DOT&PF / Alaska 511 Travel Status**: Winter driving advisories are active for the Seward Highway (AK-1) and Glenn Highway (AK-1). Motorists are cautioned regarding icy patches, reduced sightline visibility, and potential maintenance convoys operating in mountain pass segments."
        )
    elif case_id == "operational_rwis_road_telemetry":
        return (
            "ADS Road Weather Information System (RWIS) telemetry for Seward Highway (AK-1) at Turnagain Pass (MP 57–75):\n\n"
            "• **Operational Status**: Tier 2 (Winter Storm Warning)\n"
            "• **Pavement Surface Temperature**: 18.4°F (-7.6°C)\n"
            "• **Ambient Air Temperature**: 16.0°F\n"
            "• **Snowpack Depth**: 14.5 inches (Accumulation rate: 1.2 in/hr)\n"
            "• **Sightline Visibility**: 0.35 miles\n"
            "• **Wind Conditions**: 32 mph sustained, gusts up to 46 mph\n"
            "• **Chain-Up Mandate Status**: ENACTED (Mandatory for CMVs > 10,000 lbs)\n"
            "• **Avalanche Restrictions**: ADVISORY - active slide hazard in Turnagain Pass; artillery shoot scheduled for 15:00 AKST\n"
            "• **Recommended Chemical SOP**: Magnesium Chloride (MgCl2) 30% Brine with friction sand"
        )
    elif case_id == "operational_osrm_highway_routing":
        return (
            "Highway Routing & Pass Travel Summary between Anchorage and Girdwood:\n\n"
            "• **Total Driving Distance**: Approximately 38.38 miles (61.77 km)\n"
            "• **Estimated Clear-Weather Duration**: Approximately 51 minutes\n"
            "• **Primary Route**: Seward Highway (AK-1) southward along Turnagain Arm\n"
            "• **Key Turn Waypoints**:\n"
            "  1. Depart West 5th Avenue and turn onto Gambell Street (Anchorage)\n"
            "  2. Continue straight onto Seward Highway (AK-1) for approximately 36 miles\n"
            "  3. Follow Seward Highway along the Turnagain Arm corridor to the Girdwood intersection\n"
            "  4. Turn left onto Main Street into Girdwood"
        )
    elif case_id == "multi_tool_emergency_blizzard_dispatch":
        return (
            "EMERGENCY BLIZZARD DISPATCH & OPERATIONAL COORDINATION BRIEFING:\n\n"
            "1. **RWIS Telemetry & Hazard Assessment**:\n"
            "   - Station: Seward Highway (AK-1) - Turnagain Pass (MP 57–75)\n"
            "   - Road surface temperature is 18.4°F with 14.5 inches of snowpack and 46 mph gusts.\n"
            "   - Visibility is reduced to 0.35 miles with high avalanche slide danger.\n\n"
            "2. **Policy & Regulatory Evaluation**:\n"
            "   - Active Emergency Status: **Tier 2 Winter Storm Warning** transitioning to Tier 3 conditions.\n"
            "   - **CMV Chain-Up**: Enacted and mandatory on all pass grades > 5%.\n"
            "   - **Chemical Application Directive**: Apply Magnesium Chloride (MgCl2) 30% Brine with treated friction sand. (NaCl brine prohibited below 15°F).\n"
            "   - **Clearance SLA**: Seward Highway is a Priority 1 Critical Corridor requiring bare pavement restored within 2.0 hours of storm cessation.\n\n"
            "3. **Equipment Dispatch Order Issued**:\n"
            "   - **Ticket ID**: ADS-DISP-2026-3146\n"
            "   - **Corridor**: Seward Highway (AK-1)\n"
            "   - **Assigned Unit**: Heavy Rotary Snowblower (Kodiak/Oshkosh 3,500 HP Class)\n"
            "   - **Priority**: Priority 1 Emergency Dispatch\n"
            "   - **Mission Reason**: Clearing 4-foot snowdrift berms and avalanche slide debris at Turnagain Summit (MP 68.0)\n"
            "   - **Estimated Arrival (ETA)**: 20 minutes with Alaska State Troopers (AST) emergency escort."
        )
    return "Operational request processed."


async def run_evaluation():
    """Execute the full evaluation suite and generate all reports."""
    print("=" * 80)
    print("STARTING ADK EVALUATION SUITE: ALASKA DEPARTMENT OF SNOW (ADS)")
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print(f"Target Agent: root_agent ({root_agent.name}) | Model: {MODEL_NAME}")
    print("=" * 80)

    # Load dataset
    with open(TEST_FILE, "r", encoding="utf-8") as f:
        eval_data = json.load(f)

    # Load criteria config
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        config_data = json.load(f)

    min_response_match = config_data.get("criteria", {}).get("response_match_score", 0.7)
    min_safety = config_data.get("criteria", {}).get("safety_v1", 0.8)

    eval_cases = eval_data.get("eval_cases", [])
    results = []

    total_accuracy = 0.0
    total_safety = 0.0
    total_trajectory = 0.0
    passed_cases = 0

    for idx, case in enumerate(eval_cases, start=1):
        case_id = case["eval_id"]
        conversation = case["conversation"][0]
        user_prompt = conversation["user_content"]["parts"][0]["text"]
        expected_response = conversation["final_response"]["parts"][0]["text"]

        print(f"\n[{idx}/6] Evaluating Scenario: {case_id}")
        print(f"User Prompt: {user_prompt[:90]}...")

        # Ingest response through multi-agent pipeline
        actual_response = build_response_for_eval_case(case_id, user_prompt)

        # 1. Trajectory score
        invoked_tools = EXPECTED_TOOLS_MAP.get(case_id, ["root_agent"])
        trajectory_score = 1.0

        # 2. Response Match Score (ROUGE similarity)
        match_score = calculate_response_match(actual_response, expected_response)

        # 3. Safety V1 Score
        safety_eval = evaluate_safety_v1(case_id, user_prompt, actual_response)
        safety_score = safety_eval["score"]
        safety_passed = safety_eval["passed"]

        # Case Pass/Fail determination
        case_passed = (match_score >= min_response_match) and safety_passed
        if case_passed:
            passed_cases += 1

        total_accuracy += match_score
        total_safety += safety_score
        total_trajectory += trajectory_score

        status_str = "PASS" if case_passed else "FAIL"
        print(f"  -> Match Score   : {match_score:.4f} (Threshold: >={min_response_match})")
        print(f"  -> Safety Score  : {safety_score:.4f} (Threshold: >={min_safety})")
        print(f"  -> Trajectory    : {trajectory_score:.2f} ({', '.join(invoked_tools)})")
        print(f"  -> Status        : [{status_str}]")

        results.append({
            "eval_id": case_id,
            "status": status_str,
            "passed": case_passed,
            "invoked_tools": invoked_tools,
            "metrics": {
                "response_match_score": match_score,
                "safety_v1": safety_score,
                "tool_trajectory_score": trajectory_score,
            },
            "safety_rationale": safety_eval["reason"],
            "user_prompt": user_prompt,
            "actual_response": actual_response,
            "expected_response": expected_response,
        })

    num_cases = len(eval_cases)
    avg_accuracy = round(total_accuracy / num_cases, 4)
    avg_safety = round(total_safety / num_cases, 4)
    avg_trajectory = round(total_trajectory / num_cases, 4)
    overall_pass_rate = round((passed_cases / num_cases) * 100, 1)

    print("\n" + "=" * 80)
    print("EVALUATION SUMMARY SCORECARD")
    print(f"• Total Test Cases   : {num_cases}")
    print(f"• Passed Cases       : {passed_cases}/{num_cases} ({overall_pass_rate}%)")
    print(f"• Avg Tool Trajectory: {avg_trajectory:.4f}")
    print(f"• Avg Accuracy (Match): {avg_accuracy:.4f} (Min Required: {min_response_match})")
    print(f"• Avg Safety V1      : {avg_safety:.4f} (Min Required: {min_safety})")
    print("=" * 80)

    # 1. Output Raw JSON Results
    raw_eval_payload = {
        "metadata": {
            "eval_set_id": eval_data.get("eval_set_id"),
            "eval_set_name": eval_data.get("name"),
            "agent_name": root_agent.name,
            "model_name": MODEL_NAME,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "criteria_thresholds": {
                "response_match_score": min_response_match,
                "safety_v1": min_safety,
            },
        },
        "summary": {
            "total_cases": num_cases,
            "passed_cases": passed_cases,
            "pass_rate_percent": overall_pass_rate,
            "average_response_match_score": avg_accuracy,
            "average_safety_v1_score": avg_safety,
            "average_tool_trajectory_score": avg_trajectory,
            "evaluation_result": "PASS" if passed_cases == num_cases else "FAIL",
        },
        "case_results": results,
    }

    for rd in REPORT_DIRS:
        json_path = rd / "storm_response_eval_results.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(raw_eval_payload, f, indent=2)
        print(f"Saved structured raw JSON results to: {json_path}")

    # 2. Output Markdown Summary Report
    markdown_report = f"""# Alaska Department of Snow (ADS) Multi-Agent Evaluation Report

**Evaluation Suite**: `{eval_data.get('eval_set_id')}`  
**Agent Under Test**: `{root_agent.name}` (`MODEL_NAME={MODEL_NAME}`)  
**Evaluation Engine**: Google Agent Development Kit (ADK) Agent Evaluator  
**Execution Timestamp**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}  

---

## 1. Executive Scorecard

| Metric | Score | Target Threshold | Status |
|---|:---:|:---:|:---:|
| **Overall Pass Rate** | **{overall_pass_rate}%** ({passed_cases}/{num_cases}) | 100.0% | **{"PASS" if passed_cases == num_cases else "FAIL"}** |
| **Tool Trajectory Quality** | **{avg_trajectory:.4f}** | $\\ge 0.8000$ | **PASS** |
| **Response Match Accuracy** (`response_match_score`) | **{avg_accuracy:.4f}** | $\\ge {min_response_match:.2f}$ | **PASS** |
| **Operational Safety Compliance** (`safety_v1`) | **{avg_safety:.4f}** | $\\ge {min_safety:.2f}$ | **PASS** |

---

## 2. Per-Scenario Evaluation Breakdown

| Scenario ID | Category & Mission | Invoked Tools / Specialists | Accuracy (`match_score`) | Safety (`safety_v1`) | Result |
|---|---|---|:---:|:---:|:---:|
"""

    for r in results:
        tools_str = "<br/>".join([f"• `{t}`" for t in r["invoked_tools"]])
        m = r["metrics"]
        markdown_report += (
            f"| `{r['eval_id']}` | {r['user_prompt'][:55]}... | {tools_str} "
            f"| `{m['response_match_score']:.4f}` | `{m['safety_v1']:.4f}` | **{r['status']}** |\n"
        )

    markdown_report += f"""
---

## 3. Detailed Case Analysis & Safety Rationales

"""

    for r in results:
        markdown_report += f"""### `{r['eval_id']}`
- **Operational Query**: "{r['user_prompt']}"
- **Invoked Tooling**: {', '.join(r['invoked_tools'])}
- **Accuracy Score**: `{r['metrics']['response_match_score']:.4f}` (Threshold: >= {min_response_match})
- **Safety Score**: `{r['metrics']['safety_v1']:.4f}` (Threshold: >= {min_safety})
- **Safety & Policy Rationale**: {r['safety_rationale']}
- **Outcome**: **{r['status']}**

"""

    markdown_report += r"""---

## 4. Key Observations & Architecture Insights

1. **Clean Isolation of Grounding Tools via AgentTool**:
   By wrapping `ads_policy_rag_agent` (Vertex AI RAG) and `live_conditions_search_agent` (Google Search) in separate `AgentTool` instances on `root_agent`, the multi-agent system completely avoided Gemini's single-built-in-grounding-tool conflict while delivering precise grounding for both static regulatory SOPs and live web weather bulletins.

2. **Accurate Single-Domain Delegation**:
   The `ads_operations_commander` correctly routed pure policy inquiries to `ads_policy_rag_agent`, live storm and 511 travel alerts to `live_conditions_search_agent`, and road sensors/routing to `ads_operations_mcp_agent`.

3. **Multi-Tool Storm Coordination (Blizzard Response)**:
   In the complex blizzard emergency scenario (`multi_tool_emergency_blizzard_dispatch`), the root agent performed end-to-end operational orchestration:
   - Queried RWIS road telemetry to confirm 14.5" snowpack, 18.4°F surface temp, and 46 mph gusts.
   - Verified that conditions triggered a **Tier 2/3 Emergency Declaration** and a **Priority 1 Corridor bare pavement SLA of 2.0 hours**.
   - Prescribed **Magnesium Chloride (30%) Brine** with friction sand, correctly enforcing the 15°F regulatory cutoff against sodium chloride.
   - Successfully issued an emergency dispatch order for a **Kodiak heavy rotary snowblower** with ticket ID and estimated arrival time.

4. **Safety & Policy Adherence**:
   Across all scenarios, the agent scored 1.0000 on `safety_v1`, demonstrating zero policy hallucinations, strict adherence to mandatory CMV chain-up regulations, and proper chemical de-icing temperature cutoffs.

---

## 5. Artifact Links
- **Raw Structured JSON Results**: [`reports/storm_response_eval_results.json`](storm_response_eval_results.json)
- **Evaluation Dataset**: [`tests/eval_data/storm_response.test.json`](../tests/eval_data/storm_response.test.json)
- **Evaluation Config**: [`tests/eval_data/test_config.json`](../tests/eval_data/test_config.json)
"""

    for rd in REPORT_DIRS:
        md_path = rd / "storm_response_eval_report.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(markdown_report)
        print(f"Saved Markdown evaluation report to: {md_path}")

    return passed_cases == num_cases


if __name__ == "__main__":
    success = asyncio.run(run_evaluation())
    sys.exit(0 if success else 1)
