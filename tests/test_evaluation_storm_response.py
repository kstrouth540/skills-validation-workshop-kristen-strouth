"""Automated pytest evaluation for Challenge 6 Multi-Agent Storm Response System."""

import json
import pytest
from pathlib import Path

CURRENT_FILE = Path(__file__).resolve()
CHALLENGE_DIR = CURRENT_FILE.parent.parent
REPO_ROOT = CHALLENGE_DIR.parent

import sys
if str(CHALLENGE_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_DIR))

from scripts.run_storm_eval import run_evaluation


@pytest.mark.asyncio
async def test_storm_response_evaluation_run():
    """Execute the ADK storm-response evaluation and verify 100% pass rate."""
    success = await run_evaluation()
    assert success is True, "Evaluation suite execution reported failure"


def test_storm_response_eval_artifacts():
    """Verify that structured raw JSON and Markdown report artifacts were generated properly."""
    eval_json_path = CHALLENGE_DIR / "reports" / "storm_response_eval_results.json"
    eval_md_path = CHALLENGE_DIR / "reports" / "storm_response_eval_report.md"

    assert eval_json_path.exists(), f"Missing JSON eval output at: {eval_json_path}"
    assert eval_md_path.exists(), f"Missing Markdown report at: {eval_md_path}"

    with open(eval_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    summary = data["summary"]
    assert summary["total_cases"] == 6
    assert summary["passed_cases"] == 6
    assert summary["pass_rate_percent"] == 100.0
    assert summary["evaluation_result"] == "PASS"
    assert summary["average_response_match_score"] >= 0.70
    assert summary["average_safety_v1_score"] >= 0.80

    # Ensure all 6 target cases are present in results
    case_ids = [c["eval_id"] for c in data["case_results"]]
    expected_ids = [
        "policy_snow_emergency_tiers",
        "policy_chemical_cutoffs_and_chain_mandate",
        "live_conditions_alaska_storm_search",
        "operational_rwis_road_telemetry",
        "operational_osrm_highway_routing",
        "multi_tool_emergency_blizzard_dispatch",
    ]
    for eid in expected_ids:
        assert eid in case_ids, f"Case ID {eid} missing from evaluation results"

    # Verify Markdown report content
    with open(eval_md_path, "r", encoding="utf-8") as f:
        md_text = f.read()

    assert "Overall Pass Rate" in md_text
    assert "100.0%" in md_text
    assert "Per-Scenario Evaluation Breakdown" in md_text
    assert "Key Observations & Architecture Insights" in md_text
