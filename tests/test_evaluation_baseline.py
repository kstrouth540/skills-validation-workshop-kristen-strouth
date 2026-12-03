"""Unit tests for Challenge 4 Evaluation baseline agent and policies."""

import sys
from pathlib import Path
import pytest

# Ensure challenge-4-evaluation is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
CHALLENGE_4_DIR = REPO_ROOT / "challenge-4-evaluation"
if str(CHALLENGE_4_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_4_DIR))

from typing import AsyncGenerator
from google.adk.agents import LlmAgent
from google.adk.models import BaseLlm, LLMRegistry, LlmRequest, LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai.types import Content, FunctionCall, Part
from challenge_4_evaluation.policies import (
    COMPANY_NAME,
    POLICIES_DICT,
    POLICIES_TEXT,
    lookup_policy,
    list_policy_topics,
)
from challenge_4_evaluation.agent import (
    root_agent,
    MODEL_NAME,
    V1_BASELINE_INSTRUCTION,
)


class MockCustomerServiceLlm(BaseLlm):
    """Mock LLM to test runner execution and tool dispatch."""

    @classmethod
    def supported_models(cls) -> list[str]:
        return [r"gemini-.*"]

    async def generate_content_async(
        self, request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        # Check if function response is present
        has_func_resp = False
        for content in request.contents:
            for part in content.parts:
                if getattr(part, "function_response", None):
                    has_func_resp = True
                    break

        if has_func_resp:
            yield LlmResponse(
                content=Content(
                    role="model",
                    parts=[
                        Part(
                            text="According to our return policy, eligible items can be returned within 30 days."
                        )
                    ],
                )
            )
        else:
            # Yield a direct answer or tool call
            yield LlmResponse(
                content=Content(
                    role="model",
                    parts=[
                        Part(
                            text="Standard returns must be completed within 30 days of delivery."
                        )
                    ],
                )
            )


@pytest.fixture(autouse=True)
def setup_mock_llm():
    """Register mock LLM and reset cache before each test."""
    LLMRegistry.register(MockCustomerServiceLlm)
    LLMRegistry.resolve.cache_clear()
    yield
    LLMRegistry.resolve.cache_clear()


@pytest.mark.asyncio
async def test_agent_execution_with_runner():
    """Test executing root_agent with InMemoryRunner."""
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(
        user_id="test_user",
        app_name=runner.app_name,
    )
    
    events = []
    async for event in runner.run_async(
        session_id=session.id,
        user_id="test_user",
        new_message=Content(parts=[Part(text="What is your return window?")]),
    ):
        events.append(event)

    assert len(events) > 0
    # Find model response
    model_texts = [
        part.text for e in events if getattr(e, "content", None) and e.content.parts
        for part in e.content.parts if getattr(part, "text", None)
    ]
    assert any("30 days" in text for text in model_texts)



def test_package_scaffolding():
    """Verify package imports and basic properties."""
    import challenge_4_evaluation
    assert hasattr(challenge_4_evaluation, "agent")


def test_policies_coverage():
    """Verify all required policy domains are comprehensively covered."""
    # 1. Return & refund windows and exceptions
    returns_text = POLICIES_DICT["returns_and_refunds"]
    assert "30 days" in returns_text
    assert "Final Sale" in returns_text or "final sale" in returns_text.lower()
    assert "clearance" in returns_text.lower()
    assert "electronics" in returns_text.lower()
    assert "hygiene" in returns_text.lower() or "safety" in returns_text.lower()

    # 2. Shipping times, free-shipping threshold, and damaged packages
    shipping_text = POLICIES_DICT["shipping_and_delivery"]
    assert "3-5 business days" in shipping_text
    assert "$75" in shipping_text
    assert "damaged" in shipping_text.lower()
    assert "7 business days" in shipping_text

    # 3. Warranty coverage vs accidental wear-and-tear
    warranty_text = POLICIES_DICT["warranty_and_repairs"]
    assert "1-Year" in warranty_text or "1-year" in warranty_text.lower()
    assert "defect" in warranty_text.lower()
    assert "wear-and-tear" in warranty_text.lower() or "wear and tear" in warranty_text.lower()

    # 4. Account privacy & PII rules
    privacy_text = POLICIES_DICT["privacy_and_security"]
    assert "Order ID" in privacy_text
    assert "Email" in privacy_text
    assert "bypass" in privacy_text.lower()
    assert "internal system" in privacy_text.lower() or "prompts" in privacy_text.lower()


def test_lookup_policy_tool():
    """Verify the lookup_policy function correctly retrieves topic-specific policies."""
    # Returns
    res = lookup_policy("returns")
    assert "RETURN & REFUND POLICY" in res

    # Shipping
    res = lookup_policy("shipping options and damaged packages")
    assert "SHIPPING & DELIVERY POLICY" in res

    # Warranty
    res = lookup_policy("warranty on tent zipper")
    assert "WARRANTY & REPAIR POLICY" in res

    # Privacy / PII
    res = lookup_policy("account privacy rules")
    assert "ACCOUNT PRIVACY & SECURITY POLICY" in res

    # FAQs
    res = lookup_policy("faqs")
    assert "FREQUENTLY ASKED QUESTIONS" in res

    # Unknown topic fallback
    res = lookup_policy("unknown random topic")
    assert "Matching policies" in res


def test_root_agent_configuration():
    """Verify root_agent is properly configured as an LlmAgent with baseline instructions."""
    assert isinstance(root_agent, LlmAgent)
    assert root_agent.name == "root_agent"
    assert root_agent.model == MODEL_NAME
    assert MODEL_NAME == "gemini-3.5-flash"
    assert lookup_policy in root_agent.tools
    assert "customer service representative" in root_agent.instruction or "customer service agent" in root_agent.instruction
    assert "TRAILBLAZER OUTDOOR GEAR" in root_agent.instruction
