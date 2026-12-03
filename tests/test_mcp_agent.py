"""Tests for the multi-agent MCP system in challenge_3_mcp."""

import sys
from pathlib import Path
from typing import AsyncGenerator
from unittest.mock import patch
import pytest

# Ensure challenge-3-mcp is on the Python path
REPO_ROOT = Path(__file__).resolve().parent.parent
CHALLENGE_3_DIR = REPO_ROOT / "challenge-3-mcp"
if str(CHALLENGE_3_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_3_DIR))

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
    google_public_data_agent,
    root_agent,
    weather_and_routing_agent,
)


def _extract_instruction(request: LlmRequest) -> str:
    """Extracts system instruction from an LLM request."""
    if not request.config or not request.config.system_instruction:
        return ""
    sys_inst = request.config.system_instruction
    if isinstance(sys_inst, str):
        return sys_inst
    if hasattr(sys_inst, "parts"):
        return "".join(p.text or "" for p in sys_inst.parts if hasattr(p, "text"))
    return str(sys_inst)


def _get_user_text(contents: list[Content]) -> str:
    """Extracts user prompt text."""
    for content in reversed(contents):
        if content.role == "user":
            text = "".join(p.text or "" for p in content.parts if hasattr(p, "text"))
            if "BEGIN_QUOTED_AGENT_CONTENT" in text or text.startswith("For context:"):
                continue
            if text.strip():
                return text.strip()
    return ""


INVOCATIONS: list[dict] = []


class McpSystemMockLlm(BaseLlm):
    """Mock LLM to test sub-agent routing for the MCP system."""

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
            # Check keywords to route to appropriate sub-agent
            user_lower = user_text.lower()
            if any(k in user_lower for k in ["public data", "storage", "gcs", "bucket", "dataset", "radar", "nexrad", "table", "analytics"]):
                INVOCATIONS.append({
                    "agent": "root_agent",
                    "action": "route_public_data",
                })
                yield LlmResponse(
                    content=Content(
                        role="model",
                        parts=[
                            Part(
                                function_call=FunctionCall(
                                    name="transfer_to_agent",
                                    args={"agent_name": "google_public_data_agent"},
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
            INVOCATIONS.append({
                "agent": "weather_and_routing_agent",
                "query": user_text,
            })
            yield LlmResponse(
                content=Content(
                    role="model",
                    parts=[
                        Part(
                            text=(
                                "The weather in Blacksburg, VA is currently 63°F and partly sunny."
                            )
                        )
                    ],
                )
            )
        elif "you are a google cloud public data specialist" in instruction:
            INVOCATIONS.append({
                "agent": "google_public_data_agent",
                "query": user_text,
            })
            yield LlmResponse(
                content=Content(
                    role="model",
                    parts=[
                        Part(
                            text=(
                                "Google Cloud public data analysis completed: NEXRAD Level II archive located."
                            )
                        )
                    ],
                )
            )
        else:
            yield LlmResponse(
                content=Content(role="model", parts=[Part(text="Default mock response.")])
            )


@pytest.fixture(autouse=True)
def setup_mock_llm():
    """Register mock LLM and reset invocation tracking before each test."""
    INVOCATIONS.clear()
    mock_llm = McpSystemMockLlm()
    LLMRegistry.register(McpSystemMockLlm)
    LLMRegistry.resolve.cache_clear()
    with patch.object(Gemini, "generate_content_async", mock_llm.generate_content_async):
        yield
    INVOCATIONS.clear()
    LLMRegistry.resolve.cache_clear()


def test_agent_declarations_and_mcp_toolsets():
    """Verify that all three agents load cleanly with proper MCP toolset configurations."""
    # 1. Root agent checks
    assert isinstance(root_agent, LlmAgent), "root_agent must be an LlmAgent"
    assert root_agent.name == "root_agent"
    agent_model = root_agent.model.model if hasattr(root_agent.model, "model") else root_agent.model
    assert agent_model == MODEL_NAME
    assert MODEL_NAME == "gemini-2.5-flash"
    assert len(root_agent.sub_agents) == 2, "root_agent must have exactly 2 sub-agents"

    sub_agent_names = [agent.name for agent in root_agent.sub_agents]
    assert "weather_and_routing_agent" in sub_agent_names
    assert "google_public_data_agent" in sub_agent_names

    # 2. weather_and_routing_agent checks
    assert isinstance(weather_and_routing_agent, LlmAgent)
    weather_model = (
        weather_and_routing_agent.model.model
        if hasattr(weather_and_routing_agent.model, "model")
        else weather_and_routing_agent.model
    )
    assert weather_model == MODEL_NAME
    assert len(weather_and_routing_agent.tools) == 1
    w_toolset = weather_and_routing_agent.tools[0]
    assert isinstance(w_toolset, MCPToolset)
    assert isinstance(w_toolset._connection_params, StdioConnectionParams)
    server_params = w_toolset._connection_params.server_params
    assert "server.py" in str(server_params.args[0])

    # 3. google_public_data_agent checks
    assert isinstance(google_public_data_agent, LlmAgent)
    gcs_model = (
        google_public_data_agent.model.model
        if hasattr(google_public_data_agent.model, "model")
        else google_public_data_agent.model
    )
    assert gcs_model == MODEL_NAME
    assert len(google_public_data_agent.tools) == 1
    gcs_toolset = google_public_data_agent.tools[0]
    assert isinstance(gcs_toolset, MCPToolset)
    assert isinstance(gcs_toolset._connection_params, StdioConnectionParams)
    assert "gcs_server.py" in str(gcs_toolset._connection_params.server_params.args[0])


@pytest.mark.asyncio
async def test_weather_query_routed_to_weather_agent():
    """Verify weather questions are routed to weather_and_routing_agent."""
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(
        user_id="weather_traveler",
        app_name=runner.app_name,
    )

    query = "What is the upcoming weather forecast for Blacksburg, VA?"
    outputs = []

    async for event in runner.run_async(
        session_id=session.id,
        user_id="weather_traveler",
        new_message=Content(parts=[Part(text=query)]),
    ):
        if event.content and event.content.parts:
            for p in event.content.parts:
                if p.text:
                    outputs.append(p.text)

    actions = [inv.get("action") for inv in INVOCATIONS]
    agents = [inv.get("agent") for inv in INVOCATIONS]
    assert "route_weather_and_routing" in actions
    assert "weather_and_routing_agent" in agents
    assert "google_public_data_agent" not in agents
    assert len(outputs) > 0


@pytest.mark.asyncio
async def test_public_data_query_routed_to_google_public_data_agent():
    """Verify Google Cloud public datasets questions are routed to google_public_data_agent."""
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(
        user_id="data_analyst",
        app_name=runner.app_name,
    )

    query = "Inspect public datasets and weather radar archives available in Google Cloud Storage."
    outputs = []

    async for event in runner.run_async(
        session_id=session.id,
        user_id="data_analyst",
        new_message=Content(parts=[Part(text=query)]),
    ):
        if event.content and event.content.parts:
            for p in event.content.parts:
                if p.text:
                    outputs.append(p.text)

    actions = [inv.get("action") for inv in INVOCATIONS]
    agents = [inv.get("agent") for inv in INVOCATIONS]
    assert "route_public_data" in actions
    assert "google_public_data_agent" in agents
    assert "weather_and_routing_agent" not in agents
    assert len(outputs) > 0
