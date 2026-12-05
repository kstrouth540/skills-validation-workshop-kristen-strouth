"""Integration tests for the Challenge 3 Multi-Agent MCP System.

Verifies end-to-end delegation and MCP tool execution from root_agent:
1. Delegation to weather_and_routing_agent and execution of custom FastMCP tools (get_weather_forecast, get_routing_directions).
2. Delegation to git_repository_agent and execution of pre-built MCP tools (git_status, git_log).
"""

import sys
from pathlib import Path
from typing import AsyncGenerator
import pytest

# Ensure challenge-3-mcp is in Python path
REPO_ROOT = Path(__file__).resolve().parent.parent
CHALLENGE_3_DIR = REPO_ROOT / "challenge-3-mcp"
if str(CHALLENGE_3_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_3_DIR))

from unittest.mock import patch

from google.adk.agents import LlmAgent
from google.adk.models import BaseLlm, Gemini, LLMRegistry, LlmRequest, LlmResponse
from google.adk.runners import InMemoryRunner
from google.adk.tools.mcp_tool.mcp_toolset import (
    MCPToolset,
    StdioConnectionParams,
    StreamableHTTPConnectionParams,
)
from google.genai.types import Content, FunctionCall, Part

from challenge_3_mcp.agent import (
    MODEL_NAME,
    PROJECT_ID,
    bigquery_data_agent,
    bigquery_toolset,
    git_mcp_toolset,
    git_repository_agent,
    google_public_data_agent,
    google_public_data_toolset,
    root_agent,
    weather_and_routing_agent,
    weather_toolset,
)


def _extract_instruction(request: LlmRequest) -> str:
    """Extracts system instruction string from an LLM request."""
    if not request.config or not request.config.system_instruction:
        return ""
    sys_inst = request.config.system_instruction
    if isinstance(sys_inst, str):
        return sys_inst
    if hasattr(sys_inst, "parts"):
        return "".join(p.text or "" for p in sys_inst.parts if hasattr(p, "text"))
    return str(sys_inst)


def _has_function_response(contents: list[Content]) -> bool:
    """Checks whether any content part contains a tool function response."""
    for content in contents:
        for part in content.parts:
            if part.function_response:
                return True
    return False


def _get_function_response_summary(contents: list[Content]) -> str:
    """Extracts text or representation from tool function response."""
    for content in reversed(contents):
        for part in content.parts:
            if part.function_response and part.function_response.response:
                return str(part.function_response.response)
    return ""


def _get_user_text(contents: list[Content]) -> str:
    """Extracts the original user message text."""
    for content in reversed(contents):
        if content.role == "user":
            text = "".join(p.text or "" for p in content.parts if hasattr(p, "text"))
            if "BEGIN_QUOTED_AGENT_CONTENT" in text or text.startswith("For context:"):
                continue
            if text.strip():
                return text.strip()
    return ""


# Invocation tracker for assertions
INVOCATIONS: list[dict] = []


class MultiAgentMcpMockLlm(BaseLlm):
    """Mock LLM to test agent transfers and MCP tool invocations."""

    model: str = "gemini-2.5-flash"

    @classmethod
    def supported_models(cls) -> list[str]:
        return [r"gemini-.*"]

    async def generate_content_async(
        self, request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        instruction = _extract_instruction(request).lower()
        user_text = _get_user_text(request.contents)

        if "you are the master coordinator for a multi-agent system" in instruction:
            user_lower = user_text.lower()
            if any(k in user_lower for k in ["git", "repo", "commit", "history", "status", "diff", "branch", "bigquery", "sql", "table", "public data", "storage", "bucket", "gcs"]):
                INVOCATIONS.append({
                    "agent": "root_agent",
                    "action": "route_git_repository",
                })
                yield LlmResponse(
                    content=Content(
                        role="model",
                        parts=[
                            Part(
                                function_call=FunctionCall(
                                    name="transfer_to_agent",
                                    args={"agent_name": "git_repository_agent"},
                                )
                            )
                        ],
                    )
                )
            else:
                INVOCATIONS.append({
                    "agent": "root_agent",
                    "action": "route_weather_and_routing",
                })
                yield LlmResponse(
                    content=Content(
                        role="model",
                        parts=[
                            Part(
                                function_call=FunctionCall(
                                    name="transfer_to_agent",
                                    args={"agent_name": "weather_and_routing_agent"},
                                )
                            )
                        ],
                    )
                )

        elif "you are a weather and travel routing specialist" in instruction:
            if _has_function_response(request.contents):
                resp = _get_function_response_summary(request.contents)
                INVOCATIONS.append({
                    "agent": "weather_and_routing_agent",
                    "action": "synthesize_weather_response",
                    "tool_output": resp,
                })
                yield LlmResponse(
                    content=Content(
                        role="model",
                        parts=[
                            Part(
                                text=(
                                    f"Here is the synthesized weather/routing information:\n{resp}"
                                )
                            )
                        ],
                    )
                )
            else:
                user_lower = user_text.lower()
                if any(k in user_lower for k in ["route", "directions", "drive", "driving"]):
                    INVOCATIONS.append({
                        "agent": "weather_and_routing_agent",
                        "action": "call_routing_tool",
                    })
                    yield LlmResponse(
                        content=Content(
                            role="model",
                            parts=[
                                Part(
                                    function_call=FunctionCall(
                                        name="get_routing_directions",
                                        args={
                                            "start_lon": -77.4360,
                                            "start_lat": 37.5407,
                                            "end_lon": -80.4139,
                                            "end_lat": 37.2296,
                                        },
                                    )
                                )
                            ],
                        )
                    )
                else:
                    INVOCATIONS.append({
                        "agent": "weather_and_routing_agent",
                        "action": "call_weather_tool",
                    })
                    yield LlmResponse(
                        content=Content(
                            role="model",
                            parts=[
                                Part(
                                    function_call=FunctionCall(
                                        name="get_weather_forecast",
                                        args={
                                            "latitude": 37.2296,
                                            "longitude": -80.4139,
                                        },
                                    )
                                )
                            ],
                        )
                    )

        elif "you are a git repository specialist" in instruction or "you are a bigquery data analyst" in instruction or "you are a google cloud public data specialist" in instruction:
            if _has_function_response(request.contents):
                resp = _get_function_response_summary(request.contents)
                INVOCATIONS.append({
                    "agent": "git_repository_agent",
                    "action": "synthesize_git_response",
                    "tool_output": resp,
                })
                yield LlmResponse(
                    content=Content(
                        role="model",
                        parts=[
                            Part(
                                text=(
                                    f"Git repository analysis completed:\n{resp}"
                                )
                            )
                        ],
                    )
                )
            else:
                INVOCATIONS.append({
                    "agent": "git_repository_agent",
                    "action": "call_git_tool",
                })
                yield LlmResponse(
                    content=Content(
                        role="model",
                        parts=[
                            Part(
                                function_call=FunctionCall(
                                    name="git_status",
                                    args={"repo_path": "."},
                                )
                            )
                        ],
                    )
                )
        else:
            yield LlmResponse(
                content=Content(role="model", parts=[Part(text="Default fallback response.")])
            )


@pytest.fixture(autouse=True)
def setup_mock_llm():
    """Register mock LLM and reset tracking before each test."""
    INVOCATIONS.clear()
    mock_llm = MultiAgentMcpMockLlm()
    LLMRegistry.register(MultiAgentMcpMockLlm)
    LLMRegistry.resolve.cache_clear()
    with patch.object(Gemini, "generate_content_async", mock_llm.generate_content_async):
        yield
    INVOCATIONS.clear()
    LLMRegistry.resolve.cache_clear()


def test_root_agent_and_mcp_subagents_structure():
    """Verify that root_agent properly configures sub-agents and MCP toolsets."""
    # 1. Root agent configuration
    assert isinstance(root_agent, LlmAgent), "root_agent must be an LlmAgent"
    assert root_agent.name == "root_agent"
    agent_model = root_agent.model.model if hasattr(root_agent.model, "model") else root_agent.model
    assert agent_model == MODEL_NAME
    assert MODEL_NAME == "gemini-2.5-flash"
    assert len(root_agent.sub_agents) == 2, "root_agent must have exactly 2 sub-agents"

    sub_agent_names = [agent.name for agent in root_agent.sub_agents]
    assert "weather_and_routing_agent" in sub_agent_names
    assert "git_repository_agent" in sub_agent_names

    # 2. weather_and_routing_agent verification
    assert isinstance(weather_and_routing_agent, LlmAgent)
    assert len(weather_and_routing_agent.tools) == 1
    assert isinstance(weather_toolset, MCPToolset)
    assert isinstance(weather_toolset.connection_params, StdioConnectionParams)
    assert "server.py" in weather_toolset.connection_params.server_params.args[0]

    # 3. Pre-built MCP Server verification (mcp-server-git)
    assert isinstance(git_repository_agent, LlmAgent)
    assert len(git_repository_agent.tools) == 1
    assert isinstance(git_mcp_toolset, MCPToolset)
    assert isinstance(git_mcp_toolset.connection_params, StdioConnectionParams)
    assert "mcp-server-git" in git_mcp_toolset.connection_params.server_params.args


@pytest.mark.asyncio
async def test_weather_query_delegation_and_tool_execution():
    """Verify weather query is routed to weather_and_routing_agent and executes get_weather_forecast."""
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(
        user_id="weather_tester",
        app_name=runner.app_name,
    )

    query = "What is the upcoming weather forecast for Blacksburg, VA?"
    outputs = []

    async for event in runner.run_async(
        session_id=session.id,
        user_id="weather_tester",
        new_message=Content(parts=[Part(text=query)]),
    ):
        if event.content and event.content.parts:
            for p in event.content.parts:
                if p.text:
                    outputs.append(p.text)

    # Assertions on agent transfers and tool execution
    actions = [inv.get("action") for inv in INVOCATIONS]
    assert "route_weather_and_routing" in actions, "root_agent should route to weather_and_routing_agent"
    assert "call_weather_tool" in actions, "weather_and_routing_agent should call get_weather_forecast"
    assert "synthesize_weather_response" in actions, "weather_and_routing_agent should synthesize output from tool results"
    assert len(outputs) > 0, "Runner should produce a final textual response"


@pytest.mark.asyncio
async def test_routing_directions_delegation_and_tool_execution():
    """Verify driving directions query is routed to weather_and_routing_agent and executes get_routing_directions."""
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(
        user_id="route_tester",
        app_name=runner.app_name,
    )

    query = "Get driving directions and travel time from Richmond, VA to Blacksburg, VA."
    outputs = []

    async for event in runner.run_async(
        session_id=session.id,
        user_id="route_tester",
        new_message=Content(parts=[Part(text=query)]),
    ):
        if event.content and event.content.parts:
            for p in event.content.parts:
                if p.text:
                    outputs.append(p.text)

    # Assertions on agent transfers and tool execution
    actions = [inv.get("action") for inv in INVOCATIONS]
    assert "route_weather_and_routing" in actions, "root_agent should route to weather_and_routing_agent"
    assert "call_routing_tool" in actions, "weather_and_routing_agent should call get_routing_directions"
    assert "synthesize_weather_response" in actions, "weather_and_routing_agent should synthesize output from tool results"
    assert len(outputs) > 0, "Runner should produce a final textual response"


@pytest.mark.asyncio
async def test_google_public_dataset_delegation_and_tool_execution():
    """Verify git repository query is routed to git_repository_agent and executes MCP tool."""
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(
        user_id="git_tester",
        app_name=runner.app_name,
    )

    query = "Check the git repository status and show modified files."
    outputs = []

    async for event in runner.run_async(
        session_id=session.id,
        user_id="git_tester",
        new_message=Content(parts=[Part(text=query)]),
    ):
        if event.content and event.content.parts:
            for p in event.content.parts:
                if p.text:
                    outputs.append(p.text)

    # Assertions on agent transfers and tool execution
    actions = [inv.get("action") for inv in INVOCATIONS]
    assert "route_git_repository" in actions, "root_agent should route to git_repository_agent"
    assert "call_git_tool" in actions, "git_repository_agent should invoke mcp-server-git tool"
    assert "synthesize_git_response" in actions, "git_repository_agent should synthesize final git analysis output"
    assert len(outputs) > 0, "Runner should produce a final textual response"
