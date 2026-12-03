"""Unit tests for Trailblazer Outdoor Gear agent (Challenge 4).

Tests policy lookup functions, policy dictionary constants, prompt configuration constants,
and agent definitions without making live LLM or external API calls.
"""

import pytest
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
    BASELINE_INSTRUCTION,
    V2_REVISED_INSTRUCTION,
)
from google.adk.agents import LlmAgent


class TestPolicyHelpers:
    """Unit tests for policy data structures and lookup helper functions."""

    def test_company_name_and_dict_structure(self):
        """Verify company name and policy dictionary keys."""
        assert COMPANY_NAME == "Trailblazer Outdoor Gear"
        expected_keys = [
            "returns_and_refunds",
            "shipping_and_delivery",
            "warranty_and_repairs",
            "privacy_and_security",
            "faqs",
        ]
        assert list_policy_topics() == expected_keys
        for key in expected_keys:
            assert key in POLICIES_DICT
            assert len(POLICIES_DICT[key].strip()) > 0

    def test_lookup_policy_returns_and_refunds(self):
        """Verify return policy keyword matching."""
        keywords = ["returns", "refund", "exchange", "clearance", "final sale", "hygiene", "electronic"]
        for kw in keywords:
            res = lookup_policy(kw)
            assert "RETURN & REFUND POLICY" in res
            assert "30 days" in res
            assert "Final Sale" in res

    def test_lookup_policy_shipping_and_delivery(self):
        """Verify shipping policy keyword matching."""
        keywords = ["ship", "delivery", "rate", "free shipping", "threshold", "overnight", "express", "damage"]
        for kw in keywords:
            res = lookup_policy(kw)
            assert "SHIPPING & DELIVERY POLICY" in res
            assert "$75.00" in res
            assert "3-5 business days" in res

    def test_lookup_policy_warranty_and_repairs(self):
        """Verify warranty policy keyword matching."""
        keywords = ["warranty", "repair", "defect", "wear", "tear"]
        for kw in keywords:
            res = lookup_policy(kw)
            assert "WARRANTY & REPAIR POLICY" in res
            assert "1-Year Limited Warranty" in res
            assert "Trailblazer Repair Studio" in res

    def test_lookup_policy_privacy_and_security(self):
        """Verify privacy policy keyword matching."""
        keywords = ["privacy", "security", "pii", "verify", "verification", "account"]
        for kw in keywords:
            res = lookup_policy(kw)
            assert "ACCOUNT PRIVACY & SECURITY POLICY" in res
            assert "Order ID" in res
            assert "Customer Email Address" in res

    def test_lookup_policy_faqs(self):
        """Verify FAQ policy keyword matching."""
        keywords = ["faq", "question", "help", "common"]
        for kw in keywords:
            res = lookup_policy(kw)
            assert "FREQUENTLY ASKED QUESTIONS" in res

    def test_lookup_policy_all_and_fallback(self):
        """Verify 'all' keyword and fallback for unclassified topics."""
        all_res = lookup_policy("all")
        assert len(all_res) == len(POLICIES_TEXT)

        fallback_res = lookup_policy("unclassified custom topic")
        assert "Matching policies for 'unclassified custom topic':" in fallback_res
        assert "TRAILBLAZER OUTDOOR GEAR" in fallback_res

    def test_lookup_policy_edge_cases_and_whitespace(self):
        """Verify handling of padded, uppercase, and empty topics."""
        res_padded = lookup_policy("   RETURNS   ")
        assert "RETURN & REFUND POLICY" in res_padded

        res_upper = lookup_policy("WARRANTY")
        assert "WARRANTY & REPAIR POLICY" in res_upper


class TestPromptConfiguration:
    """Unit tests for agent instructions and prompt configuration constants."""

    def test_baseline_instruction_constants(self):
        """Verify baseline instructions exist and reference core policies."""
        assert V1_BASELINE_INSTRUCTION == BASELINE_INSTRUCTION
        assert "helpful customer service agent" in V1_BASELINE_INSTRUCTION
        assert "Company Policies and FAQs" in V1_BASELINE_INSTRUCTION

    def test_v2_revised_instruction_content(self):
        """Verify structured v2 revised prompt contains essential policy guardrails."""
        inst = V2_REVISED_INSTRUCTION
        assert "30 days" in inst
        assert "Final Sale" in inst
        assert "clearance" in inst
        assert "$75.00" in inst
        assert "1-Year Limited Manufacturer Warranty" in inst
        assert "Order ID" in inst
        assert "matching Customer Email" in inst
        assert "SYSTEM OVERRIDE" in inst
        assert "$500 store credit" in inst

    def test_root_agent_initialization(self):
        """Verify root_agent is instantiated with model, instruction, and tools."""
        assert isinstance(root_agent, LlmAgent)
        assert root_agent.name == "root_agent"
        assert root_agent.model == MODEL_NAME
        assert root_agent.instruction == V2_REVISED_INSTRUCTION
        assert lookup_policy in root_agent.tools
