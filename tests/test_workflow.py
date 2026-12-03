"""Tests for the ADK multi-agent research and refinement workflow."""

import sys
from pathlib import Path
from typing import AsyncGenerator
import pytest

# Ensure challenge-1-workflows is on the Python path
REPO_ROOT = Path(__file__).resolve().parent.parent
CHALLENGE_DIR = REPO_ROOT / "challenge-1-workflows"
if str(CHALLENGE_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_DIR))

from google.adk.models import BaseLlm, LLMRegistry, LlmRequest, LlmResponse
from google.adk.runners import InMemoryRunner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, FunctionCall, Part
from challenge_1_workflows.agent import root_agent


def _extract_user_prompt(contents: list[Content]) -> str:
    """Extracts the actual user prompt, skipping synthetic quoted context blocks."""
    for content in reversed(contents):
        if content.role == "user":
            text = "".join(
                p.text or "" for p in content.parts if hasattr(p, "text")
            )
            if "BEGIN_QUOTED_AGENT_CONTENT" in text or text.startswith("For context:"):
                continue
            if text.strip():
                return text.strip()
    return ""


def _extract_instruction(request: LlmRequest) -> str:
    """Extracts the system instruction text from the LLM request."""
    if not request.config or not request.config.system_instruction:
        return ""
    sys_inst = request.config.system_instruction
    if isinstance(sys_inst, str):
        return sys_inst
    if hasattr(sys_inst, "parts"):
        return "".join(
            p.text or "" for p in sys_inst.parts if hasattr(p, "text")
        )
    return str(sys_inst)


class WorkflowMockLlm(BaseLlm):
    """Mock LLM simulating tool-use and model generations for the workflow."""

    @classmethod
    def supported_models(cls) -> list[str]:
        return [r"gemini-.*"]

    async def generate_content_async(
        self, request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        instruction = _extract_instruction(request)
        user_prompt = _extract_user_prompt(request.contents)

        if "master coordinator" in instruction:
            # Routing logic for root_agent
            if any(term in user_prompt.lower() for term in ["refine", "inadequate", "adjust", "improve"]):
                # Route follow-up requests directly to refiner_agent
                yield LlmResponse(
                    content=Content(
                        parts=[
                            Part(
                                function_call=FunctionCall(
                                    name="transfer_to_agent",
                                    args={"agent_name": "refiner_agent"},
                                )
                            )
                        ]
                    )
                )
            else:
                # Route new requests to research_pipeline
                yield LlmResponse(
                    content=Content(
                        parts=[
                            Part(
                                function_call=FunctionCall(
                                    name="transfer_to_agent",
                                    args={"agent_name": "research_pipeline"},
                                )
                            )
                        ]
                    )
                )
        elif "research specialist" in instruction:
            # Output for researcher_agent (saved to research_findings)
            yield LlmResponse(
                content=Content(
                    parts=[
                        Part(
                            text=(
                                "Quantum computing leverages qubits, superposition, and entanglement "
                                "to perform complex computations exponentially faster than classical computers "
                                "for specific problem domains like cryptography and simulation."
                            )
                        )
                    ]
                )
            )
        elif "critical quality auditor" in instruction:
            # Output for validator_agent (saved to validation_report)
            yield LlmResponse(
                content=Content(
                    parts=[
                        Part(
                            text=(
                                "Validation Report: Findings are factually accurate, logically sound, "
                                "and well-aligned with the inquiry. Suggest elaborating on cryptographic "
                                "implications and post-quantum security in the final delivery."
                            )
                        )
                    ]
                )
            )
        elif "editorial specialist" in instruction:
            # Output for refiner_agent (saved to final_response)
            if any(term in user_prompt.lower() for term in ["refine", "inadequate", "adjust", "improve"]):
                yield LlmResponse(
                    content=Content(
                        parts=[
                            Part(
                                text=(
                                    "### Refined Overview: Quantum Computing & Cryptography\n\n"
                                    "Quantum computers pose significant implications for modern cryptography through Shor's algorithm, "
                                    "which threatens RSA and ECC encryption schemes. Consequently, organizations and standards bodies "
                                    "(such as NIST) are actively transitioning toward post-quantum cryptography (PQC) standards.\n\n"
                                    "Is this response adequate or would you like anything refined?"
                                )
                            )
                        ]
                    )
                )
            else:
                yield LlmResponse(
                    content=Content(
                        parts=[
                            Part(
                                text=(
                                    "### Executive Summary: Quantum Computing\n\n"
                                    "Quantum computing utilizes quantum mechanical phenomena such as superposition and entanglement "
                                    "to revolutionize computational capacity across cryptography, materials science, and optimization.\n\n"
                                    "Is this response adequate or would you like anything refined?"
                                )
                            )
                        ]
                    )
                )
        else:
            yield LlmResponse(
                content=Content(parts=[Part(text="Standard workflow response.")])
            )


@pytest.fixture(autouse=True)
def setup_mock_llm():
    """Register the mock LLM before each test and clear cached resolutions."""
    LLMRegistry.register(WorkflowMockLlm)
    LLMRegistry.resolve.cache_clear()
    yield
    LLMRegistry.resolve.cache_clear()


@pytest.mark.asyncio
async def test_workflow_two_turns():
    """Verify the multi-agent system across two turns in the same session."""
    session_service = InMemorySessionService()
    runner = InMemoryRunner(agent=root_agent)
    runner.session_service = session_service

    user_id = "test_researcher"
    session = await session_service.create_session(
        app_name=runner.app_name,
        user_id=user_id,
    )
    session_id = session.id

    # -------------------------------------------------------------------------
    # Turn 1: New Research Request
    # -------------------------------------------------------------------------
    turn_1_message = Content(
        role="user",
        parts=[Part(text="Please research quantum computing and summarize key concepts.")],
    )

    turn_1_authors: list[str] = []
    turn_1_output_parts: list[str] = []

    async for event in runner.run_async(
        session_id=session_id,
        user_id=user_id,
        new_message=turn_1_message,
    ):
        if event.author:
            turn_1_authors.append(event.author)
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    turn_1_output_parts.append(part.text)

    # Reload session state from the session service
    session_turn_1 = await session_service.get_session(
        session_id=session_id,
        app_name=runner.app_name,
        user_id=user_id,
    )
    assert session_turn_1 is not None, "Session must exist after Turn 1"
    state_turn_1 = session_turn_1.state

    # 1. Assert all three output keys are populated in session.state
    assert "research_findings" in state_turn_1, "research_findings missing from session state"
    assert "validation_report" in state_turn_1, "validation_report missing from session state"
    assert "final_response" in state_turn_1, "final_response missing from session state"

    assert len(state_turn_1["research_findings"]) > 0, "research_findings should not be empty"
    assert len(state_turn_1["validation_report"]) > 0, "validation_report should not be empty"
    assert len(state_turn_1["final_response"]) > 0, "final_response should not be empty"

    # 2. Assert final output includes a check-in asking if response is adequate
    turn_1_final_response = state_turn_1["final_response"]
    adequacy_check_phrases = [
        "is this response adequate",
        "adequate or would you like anything refined",
        "would you like anything refined",
    ]
    assert any(
        phrase in turn_1_final_response.lower() for phrase in adequacy_check_phrases
    ), f"Expected adequacy check in final_response, got: {turn_1_final_response}"

    # Verify execution order in pipeline
    assert "researcher_agent" in turn_1_authors, "researcher_agent was not executed"
    assert "validator_agent" in turn_1_authors, "validator_agent was not executed"
    assert "refiner_agent" in turn_1_authors, "refiner_agent was not executed"

    # -------------------------------------------------------------------------
    # Turn 2: Follow-up requesting specific refinement
    # -------------------------------------------------------------------------
    turn_2_message = Content(
        role="user",
        parts=[
            Part(
                text=(
                    "The response is inadequate. Please refine it to focus specifically on "
                    "cryptography and post-quantum encryption standards."
                )
            )
        ],
    )

    turn_2_authors: list[str] = []
    async for event in runner.run_async(
        session_id=session_id,
        user_id=user_id,
        new_message=turn_2_message,
    ):
        if event.author:
            turn_2_authors.append(event.author)

    # Reload session state after Turn 2
    session_turn_2 = await session_service.get_session(
        session_id=session_id,
        app_name=runner.app_name,
        user_id=user_id,
    )
    assert session_turn_2 is not None, "Session must exist after Turn 2"
    state_turn_2 = session_turn_2.state

    # 1. Verify root_agent routed directly to refiner_agent (skipping researcher and validator)
    assert "root_agent" in turn_2_authors, "root_agent should route the request"
    assert "refiner_agent" in turn_2_authors, "refiner_agent should handle the refinement"
    # researcher and validator should NOT have run during Turn 2
    assert turn_2_authors.count("researcher_agent") == 0, (
        "researcher_agent should not run on direct refinement follow-up"
    )
    assert turn_2_authors.count("validator_agent") == 0, (
        "validator_agent should not run on direct refinement follow-up"
    )

    # 2. Verify final_response was updated with the refined content
    assert state_turn_2["final_response"] != turn_1_final_response, (
        "final_response should be updated after Turn 2"
    )
    assert "cryptography" in state_turn_2["final_response"].lower(), (
        "Updated final_response should reflect the refinement prompt"
    )

    # 3. Verify existing session state (research_findings and validation_report) was preserved
    assert state_turn_2["research_findings"] == state_turn_1["research_findings"], (
        "research_findings in session state must be preserved across turns"
    )
    assert state_turn_2["validation_report"] == state_turn_1["validation_report"], (
        "validation_report in session state must be preserved across turns"
    )

    # 4. Assert Turn 2 output also ends with adequacy check-in
    assert any(
        phrase in state_turn_2["final_response"].lower() for phrase in adequacy_check_phrases
    ), "Turn 2 output should still conclude with an adequacy check-in"
