"""Tests for the dual-grounding multi-agent system in challenge_2_rag."""

import sys
from pathlib import Path
from typing import AsyncGenerator
import pytest

# Ensure challenge-2-rag is on the Python path
REPO_ROOT = Path(__file__).resolve().parent.parent
CHALLENGE_2_DIR = REPO_ROOT / "challenge-2-rag"
if str(CHALLENGE_2_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_2_DIR))

from google.adk.agents import LlmAgent
from google.adk.models import BaseLlm, LLMRegistry, LlmRequest, LlmResponse
from google.adk.runners import InMemoryRunner
from google.adk.tools import VertexAiSearchTool, google_search
from google.adk.tools.agent_tool import AgentTool
from google.genai.types import Content, FunctionCall, Part

from challenge_2_rag.agent import (
    MODEL_NAME,
    full_datastore_id,
    pokemon_rag_agent,
    root_agent,
    web_search_agent,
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


def _has_function_response(contents: list[Content]) -> bool:
    """Checks whether any content part contains a function response."""
    for content in contents:
        for part in content.parts:
            if part.function_response:
                return True
    return False


def _get_user_text(contents: list[Content]) -> str:
    """Extracts user prompt text, ignoring synthetic quoted context."""
    for content in reversed(contents):
        if content.role == "user":
            text = "".join(p.text or "" for p in content.parts if hasattr(p, "text"))
            if "BEGIN_QUOTED_AGENT_CONTENT" in text or text.startswith("For context:"):
                continue
            if text.strip():
                return text.strip()
    return ""


INVOCATIONS: list[dict] = []


class RagAgentMockLlm(BaseLlm):
    """Mock LLM to test tool dispatch and response synthesis."""

    @classmethod
    def supported_models(cls) -> list[str]:
        return [r"gemini-.*"]

    async def generate_content_async(
        self, request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        instruction = _extract_instruction(request)
        user_text = _get_user_text(request.contents)

        if "master coordinator" in instruction:
            # Root coordinator routing
            if _has_function_response(request.contents):
                # Function response received, synthesize final output
                INVOCATIONS.append({
                    "agent": "root_agent",
                    "action": "synthesize",
                })
                yield LlmResponse(
                    content=Content(
                        role="model",
                        parts=[
                            Part(
                                text=(
                                    f"Synthesized response based on grounded tool data for: {user_text}"
                                )
                            )
                        ],
                    )
                )
            else:
                # Decide which tool to call based on query keywords
                if any(k in user_text.lower() for k in ["tournament", "championship", "news", "live", "winner"]):
                    INVOCATIONS.append({
                        "agent": "root_agent",
                        "action": "call_web_search",
                    })
                    yield LlmResponse(
                        content=Content(
                            role="model",
                            parts=[
                                Part(
                                    function_call=FunctionCall(
                                        name="web_search_agent",
                                        args={"request": user_text},
                                    )
                                )
                            ],
                        )
                    )
                else:
                    INVOCATIONS.append({
                        "agent": "root_agent",
                        "action": "call_pokemon_rag",
                    })
                    yield LlmResponse(
                        content=Content(
                            role="model",
                            parts=[
                                Part(
                                    function_call=FunctionCall(
                                        name="pokemon_rag_agent",
                                        args={"request": user_text},
                                    )
                                )
                            ],
                        )
                    )
        elif "PokeAPI datastore" in instruction:
            INVOCATIONS.append({
                "agent": "pokemon_rag_agent",
                "query": user_text,
            })
            yield LlmResponse(
                content=Content(
                    role="model",
                    parts=[
                        Part(
                            text=(
                                "Pikachu is an Electric-type Pokémon with Base Stats: "
                                "HP 35, Attack 55, Defense 40, Speed 90."
                            )
                        )
                    ],
                )
            )
        elif "live web research" in instruction:
            INVOCATIONS.append({
                "agent": "web_search_agent",
                "query": user_text,
            })
            yield LlmResponse(
                content=Content(
                    role="model",
                    parts=[
                        Part(
                            text=(
                                "The 2026 Pokémon World Championships concluded recently with "
                                "the Master Division championship trophy awarded to Team Electric."
                            )
                        )
                    ],
                )
            )
        else:
            yield LlmResponse(content=Content(role="model", parts=[Part(text="Default fallback response.")]))


@pytest.fixture(autouse=True)
def setup_mock_llm():
    """Register mock LLM and reset tracking before each test."""
    INVOCATIONS.clear()
    LLMRegistry.register(RagAgentMockLlm)
    LLMRegistry.resolve.cache_clear()
    yield
    INVOCATIONS.clear()
    LLMRegistry.resolve.cache_clear()


def test_root_agent_loads_and_tool_declarations():
    """Verify root_agent loads cleanly and inspect tool declarations."""
    # 1. Assert root_agent configuration
    assert isinstance(root_agent, LlmAgent), "root_agent must be an LlmAgent"
    assert root_agent.name == "root_agent"
    assert root_agent.model == MODEL_NAME
    assert MODEL_NAME == "gemini-3.8-flash"
    assert len(root_agent.tools) == 2, "root_agent must have exactly 2 tools"

    # 2. Assert both tools are AgentTool instances wrapping the respective sub-agents
    tool_names = [tool.name for tool in root_agent.tools]
    assert "pokemon_rag_agent" in tool_names, "pokemon_rag_agent tool missing from root_agent"
    assert "web_search_agent" in tool_names, "web_search_agent tool missing from root_agent"
    for tool in root_agent.tools:
        assert isinstance(tool, AgentTool), f"Tool {tool.name} must be an instance of AgentTool"

    # 3. Assert pokemon_rag_agent configuration and single VertexAiSearchTool
    assert isinstance(pokemon_rag_agent, LlmAgent)
    assert pokemon_rag_agent.model == MODEL_NAME
    assert len(pokemon_rag_agent.tools) == 1, "pokemon_rag_agent must have exactly 1 tool"
    rag_tool = pokemon_rag_agent.tools[0]
    assert isinstance(rag_tool, VertexAiSearchTool)
    assert rag_tool.data_store_id == full_datastore_id
    assert "projects/" in full_datastore_id
    assert "collections/default_collection/dataStores/" in full_datastore_id

    # 4. Assert web_search_agent configuration and single google_search tool
    assert isinstance(web_search_agent, LlmAgent)
    assert web_search_agent.model == MODEL_NAME
    assert len(web_search_agent.tools) == 1, "web_search_agent must have exactly 1 tool"
    assert web_search_agent.tools[0] == google_search


@pytest.mark.asyncio
async def test_pokedex_stats_lookup_routed_to_pokemon_rag():
    """Verify a Pokédex stats lookup query routes to pokemon_rag_agent."""
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(
        user_id="pokedex_trainer",
        app_name=runner.app_name,
    )

    query = "What are Pikachu's base stats, abilities, and type in the Pokédex?"
    final_output = []

    async for event in runner.run_async(
        session_id=session.id,
        user_id="pokedex_trainer",
        new_message=Content(parts=[Part(text=query)]),
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    final_output.append(part.text)

    # Verify that root_agent invoked pokemon_rag_agent
    invocations = INVOCATIONS
    actions = [inv.get("action") or inv.get("agent") for inv in invocations]
    assert "call_pokemon_rag" in actions, "root_agent should decide to call pokemon_rag_agent"
    assert "pokemon_rag_agent" in [inv.get("agent") for inv in invocations], (
        "pokemon_rag_agent should be invoked for Pokédex stats lookup"
    )
    # Ensure web_search_agent was NOT invoked
    assert "web_search_agent" not in [inv.get("agent") for inv in invocations], (
        "web_search_agent should not be called for static Pokédex lookup"
    )

    assert len(final_output) > 0, "Expected output from root_agent run"


@pytest.mark.asyncio
async def test_live_news_query_routed_to_web_search():
    """Verify a live news/current-events query routes to web_search_agent."""
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(
        user_id="news_follower",
        app_name=runner.app_name,
    )

    query = "Who won the recent 2026 Pokémon World Championships tournament?"
    final_output = []

    async for event in runner.run_async(
        session_id=session.id,
        user_id="news_follower",
        new_message=Content(parts=[Part(text=query)]),
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    final_output.append(part.text)

    # Verify that root_agent invoked web_search_agent
    invocations = INVOCATIONS
    actions = [inv.get("action") or inv.get("agent") for inv in invocations]
    assert "call_web_search" in actions, "root_agent should decide to call web_search_agent"
    assert "web_search_agent" in [inv.get("agent") for inv in invocations], (
        "web_search_agent should be invoked for live tournament news"
    )
    # Ensure pokemon_rag_agent was NOT invoked
    assert "pokemon_rag_agent" not in [inv.get("agent") for inv in invocations], (
        "pokemon_rag_agent should not be called for live current-events news"
    )

    assert len(final_output) > 0, "Expected output from root_agent run"
