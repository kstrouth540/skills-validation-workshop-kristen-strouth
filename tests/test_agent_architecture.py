"""Unit and architecture verification tests for Challenge 6 Multi-Agent System."""

import sys
from pathlib import Path
import pytest

# Ensure challenge_6_dept_of_snow package is importable
CURRENT_FILE = Path(__file__).resolve()
PACKAGE_ROOT = CURRENT_FILE.parent.parent / "challenge_6_dept_of_snow"
if str(PACKAGE_ROOT.parent) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT.parent))

from google.adk.agents import LlmAgent
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.retrieval.vertex_ai_rag_retrieval import VertexAiRagRetrieval
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
from google.adk.tools.google_search_tool import GoogleSearchTool

import challenge_6_dept_of_snow.agent as ads_agent


# ==============================================================================
# 1. Package Import & Agent Existence Tests
# ==============================================================================

def test_agent_package_exports():
    """Verify that all 4 agents and backward-compatible aliases are exported."""
    assert hasattr(ads_agent, "root_agent"), "root_agent must be exported"
    assert hasattr(ads_agent, "ads_policy_rag_agent"), "ads_policy_rag_agent must be exported"
    assert hasattr(ads_agent, "live_conditions_search_agent"), "live_conditions_search_agent must be exported"
    assert hasattr(ads_agent, "ads_operations_mcp_agent"), "ads_operations_mcp_agent must be exported"

    # Aliases
    assert ads_agent.agent is ads_agent.root_agent
    assert ads_agent.ads_dispatch_agent is ads_agent.root_agent


def test_agents_are_llm_agents_with_correct_model():
    """Verify that every agent is an LlmAgent using gemini-3.8-flash."""
    agents = [
        ads_agent.root_agent,
        ads_agent.ads_policy_rag_agent,
        ads_agent.live_conditions_search_agent,
        ads_agent.ads_operations_mcp_agent,
    ]

    for ag in agents:
        assert isinstance(ag, LlmAgent), f"{ag.name} should be an instance of LlmAgent"
        model_str = ag.model.model if hasattr(ag.model, "model") else str(ag.model)
        assert "gemini-3.8-flash" in model_str, f"{ag.name} model is {ag.model}, expected gemini-3.8-flash"


def test_agents_have_thorough_descriptions_and_instructions():
    """Verify that all agents contain descriptive metadata and operational instructions."""
    agents = [
        ads_agent.root_agent,
        ads_agent.ads_policy_rag_agent,
        ads_agent.live_conditions_search_agent,
        ads_agent.ads_operations_mcp_agent,
    ]

    for ag in agents:
        assert ag.description and len(ag.description.strip()) > 30, (
            f"Agent '{ag.name}' description is too short or missing: {ag.description!r}"
        )
        assert ag.instruction and len(ag.instruction.strip()) > 100, (
            f"Agent '{ag.name}' instruction is too short or missing"
        )


# ==============================================================================
# 2. Specialist Agent Tools & Isolation Tests
# ==============================================================================

def test_ads_policy_rag_agent_configuration():
    """Verify ads_policy_rag_agent uses VertexAiRagRetrieval exclusively."""
    agent = ads_agent.ads_policy_rag_agent
    assert len(agent.tools) == 1, f"Expected 1 tool for policy agent, found {len(agent.tools)}"

    tool = agent.tools[0]
    assert isinstance(tool, VertexAiRagRetrieval), (
        f"Expected tool to be VertexAiRagRetrieval, found {type(tool)}"
    )
    assert tool.name == "ads_policy_retrieval"
    assert "emergency" in tool.description.lower() or "policy" in tool.description.lower()


def test_live_conditions_search_agent_configuration():
    """Verify live_conditions_search_agent uses google_search exclusively."""
    agent = ads_agent.live_conditions_search_agent
    assert len(agent.tools) == 1, f"Expected 1 tool for search agent, found {len(agent.tools)}"

    tool = agent.tools[0]
    assert isinstance(tool, GoogleSearchTool), (
        f"Expected tool to be GoogleSearchTool, found {type(tool)}"
    )


def test_ads_operations_mcp_agent_configuration():
    """Verify ads_operations_mcp_agent connects to both OSRM and ADS FastMCP servers."""
    agent = ads_agent.ads_operations_mcp_agent
    assert len(agent.tools) == 2, f"Expected 2 MCP toolsets, found {len(agent.tools)}"

    for tool in agent.tools:
        assert isinstance(tool, MCPToolset), (
            f"Expected tool to be MCPToolset, found {type(tool)}"
        )
        assert tool.connection_params is not None
        server_params = tool.connection_params.server_params
        assert server_params.command == sys.executable
        args = server_params.args
        assert len(args) == 1
        script_path = Path(args[0])
        assert script_path.exists(), f"MCP server script does not exist: {script_path}"
        assert script_path.name in ("osrm_routing_server.py", "ads_backend_server.py")


# ==============================================================================
# 3. Root Agent Integration & Grounding Conflict Resolution Tests
# ==============================================================================

def test_root_agent_tool_composition():
    """Verify root_agent integrates all 3 specialists via AgentTool, preventing grounding conflicts."""
    agent = ads_agent.root_agent
    assert len(agent.tools) == 3, f"Expected 3 tools on root_agent, found {len(agent.tools)}"

    tool_names = []
    for tool in agent.tools:
        assert isinstance(tool, AgentTool), (
            f"Root agent tool must be wrapped in AgentTool, got {type(tool)}"
        )
        tool_names.append(tool.name)

    assert "ads_policy_rag_agent" in tool_names
    assert "live_conditions_search_agent" in tool_names
    assert "ads_operations_mcp_agent" in tool_names


def test_root_agent_instruction_covers_routing_and_coordination():
    """Verify root_agent instruction details single-domain and multi-specialist storm workflows."""
    inst = ads_agent.root_agent.instruction
    assert "ads_policy_rag_agent" in inst
    assert "live_conditions_search_agent" in inst
    assert "ads_operations_mcp_agent" in inst
    assert "SINGLE-DOMAIN" in inst or "single-domain" in inst.lower()
    assert "COORDINATION" in inst or "coordination" in inst.lower()
