"""Tests for HTTP 429 retry handling and ADK Agent RetryConfig."""

import importlib
import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch
import httpx
import pytest

# Ensure challenge-3-mcp is in Python path
REPO_ROOT = Path(__file__).resolve().parent.parent
CHALLENGE_3_DIR = REPO_ROOT / "challenge-3-mcp"
if str(CHALLENGE_3_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_3_DIR))

from google.adk.models import Gemini
from google.adk.workflow import RetryConfig
from google.genai import types
from challenge_3_mcp.agent import (
    AGENT_RETRY_CONFIG,
    MODEL_NAME,
    RETRY_OPTIONS,
    bigquery_data_agent,
    git_repository_agent,
    root_agent,
    weather_and_routing_agent,
)
from mcp_server.server import _fetch_with_retry


def test_agent_retry_config_configuration():
    """Verify that all challenge_3_mcp agents are equipped with AGENT_RETRY_CONFIG."""
    assert isinstance(AGENT_RETRY_CONFIG, RetryConfig)
    assert AGENT_RETRY_CONFIG.max_attempts == 4
    assert AGENT_RETRY_CONFIG.initial_delay == 1.0
    assert AGENT_RETRY_CONFIG.max_delay == 30.0
    assert AGENT_RETRY_CONFIG.backoff_factor == 2.0
    assert AGENT_RETRY_CONFIG.jitter == 1.0

    # Verify attachment to all agents
    assert root_agent.retry_config == AGENT_RETRY_CONFIG
    assert weather_and_routing_agent.retry_config == AGENT_RETRY_CONFIG
    assert git_repository_agent.retry_config == AGENT_RETRY_CONFIG
    assert bigquery_data_agent.retry_config == AGENT_RETRY_CONFIG


def test_gemini_http_retry_options_configuration():
    """Verify that all challenge_3_mcp agents have Gemini model adapter with HttpRetryOptions."""
    assert isinstance(RETRY_OPTIONS, types.HttpRetryOptions)
    assert RETRY_OPTIONS.attempts == 6
    assert RETRY_OPTIONS.initial_delay == 2.0
    assert RETRY_OPTIONS.exp_base == 2.0
    assert RETRY_OPTIONS.max_delay == 30.0
    assert RETRY_OPTIONS.jitter == 1.0
    assert set(RETRY_OPTIONS.http_status_codes) == {429, 500, 502, 503, 504}

    # Verify model adapter on all agents
    for agent in [root_agent, weather_and_routing_agent, git_repository_agent]:
        assert isinstance(agent.model, Gemini)
        assert agent.model.model == MODEL_NAME
        assert agent.model.retry_options == RETRY_OPTIONS


def test_gemini_model_env_var_override():
    """Verify that GEMINI_MODEL environment variable dynamically overrides the model name."""
    with patch.dict(os.environ, {"GEMINI_MODEL": "gemini-2.5-pro"}):
        import challenge_3_mcp.agent as agent_module
        importlib.reload(agent_module)
        assert agent_module.MODEL_NAME == "gemini-2.5-pro"
        assert agent_module.root_agent.model.model == "gemini-2.5-pro"
        assert agent_module.weather_and_routing_agent.model.model == "gemini-2.5-pro"
        assert agent_module.git_repository_agent.model.model == "gemini-2.5-pro"
        assert agent_module.bigquery_data_agent.model.model == "gemini-2.5-pro"

    # Restore default
    import challenge_3_mcp.agent as agent_module
    importlib.reload(agent_module)
    assert agent_module.MODEL_NAME == "gemini-2.5-flash"


@pytest.mark.asyncio
async def test_mcp_fetch_with_retry_recovers_from_429():
    """Verify _fetch_with_retry recovers when initial request returns HTTP 429."""
    url = "https://api.weather.gov/points/37.2296,-80.4139"

    resp_429 = httpx.Response(
        status_code=429,
        headers={"Retry-After": "0.01"},
        request=httpx.Request("GET", url),
    )
    resp_200 = httpx.Response(
        status_code=200,
        json={"properties": {"forecast": "https://api.weather.gov/gridpoints/RNK/58,66/forecast"}},
        request=httpx.Request("GET", url),
    )

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get = AsyncMock(side_effect=[resp_429, resp_200])

    result = await _fetch_with_retry(
        mock_client,
        url,
        max_retries=3,
        initial_delay=0.01,
        max_delay=0.1,
    )

    assert result.status_code == 200
    assert mock_client.get.call_count == 2


@pytest.mark.asyncio
async def test_mcp_fetch_with_retry_recovers_from_503_service_unavailable():
    """Verify _fetch_with_retry retries transient 503 Service Unavailable responses."""
    url = "http://router.project-osrm.org/route/v1/driving/-80.4139,37.2296;-80.4089,37.2155"

    resp_503 = httpx.Response(
        status_code=503,
        request=httpx.Request("GET", url),
    )
    resp_200 = httpx.Response(
        status_code=200,
        json={"code": "Ok", "routes": [{"distance": 1000.0, "duration": 120.0, "legs": []}]},
        request=httpx.Request("GET", url),
    )

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get = AsyncMock(side_effect=[resp_503, resp_200])

    result = await _fetch_with_retry(
        mock_client,
        url,
        max_retries=3,
        initial_delay=0.01,
        max_delay=0.1,
    )

    assert result.status_code == 200
    assert mock_client.get.call_count == 2


@pytest.mark.asyncio
async def test_mcp_fetch_with_retry_exhaustion():
    """Verify _fetch_with_retry returns final response after exhausting max retries."""
    url = "https://api.weather.gov/points/37.2296,-80.4139"

    resp_429 = httpx.Response(
        status_code=429,
        text="Rate limit exceeded",
        request=httpx.Request("GET", url),
    )

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get = AsyncMock(return_value=resp_429)

    result = await _fetch_with_retry(
        mock_client,
        url,
        max_retries=2,
        initial_delay=0.01,
        max_delay=0.05,
    )

    assert result.status_code == 429
    # Initial attempt + 2 retries = 3 calls
    assert mock_client.get.call_count == 3
