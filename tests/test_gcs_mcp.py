"""Unit tests for the Google Cloud Public Datasets MCP Server (mcp_server/gcs_server.py)."""

import sys
from pathlib import Path
import pytest
from unittest.mock import AsyncMock, patch
import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
CHALLENGE_3_DIR = REPO_ROOT / "challenge-3-mcp"
if str(CHALLENGE_3_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_3_DIR))

from mcp_server.gcs_server import (
    get_dataset_details,
    inspect_public_bucket,
    list_public_datasets,
    mcp,
)


@pytest.mark.asyncio
async def test_list_public_datasets():
    """Verify list_public_datasets returns curated Google Cloud datasets."""
    result = await list_public_datasets()
    assert "Available Google Cloud Public Datasets" in result
    assert "noaa_nexrad" in result
    assert "gcp-public-data-nexrad-l2" in result
    assert "landsat" in result
    assert "covid19_open_data" in result


@pytest.mark.asyncio
async def test_get_dataset_details_valid():
    """Verify get_dataset_details returns accurate metadata for known keys."""
    result = await get_dataset_details("noaa_nexrad")
    assert "Google Cloud Public Dataset: noaa_nexrad" in result
    assert "Weather & Radar" in result
    assert "gs://gcp-public-data-nexrad-l2" in result
    assert "Public Read" in result


@pytest.mark.asyncio
async def test_get_dataset_details_invalid():
    """Verify get_dataset_details returns a helpful error for unknown keys."""
    result = await get_dataset_details("unknown_dataset_xyz")
    assert "Unknown dataset key 'unknown_dataset_xyz'" in result
    assert "Available keys:" in result


@pytest.mark.asyncio
async def test_inspect_public_bucket_mocked_success():
    """Verify inspect_public_bucket parses GCS JSON API response."""
    mock_payload = {
        "items": [
            {"name": "2024/05/01/KFCX/KFCX20240501_000000_V06", "size": "1048576", "updated": "2024-05-01T00:05:00Z"},
            {"name": "2024/05/01/KFCX/KFCX20240501_000500_V06", "size": "2097152", "updated": "2024-05-01T00:10:00Z"},
        ],
        "prefixes": ["2024/05/01/KFCX/"],
    }
    mock_resp = httpx.Response(
        status_code=200,
        json=mock_payload,
        request=httpx.Request("GET", "https://storage.googleapis.com/storage/v1/b/gcp-public-data-nexrad-l2/o"),
    )

    with patch("httpx.AsyncClient.get", AsyncMock(return_value=mock_resp)):
        result = await inspect_public_bucket("gcp-public-data-nexrad-l2", prefix="2024/05/01/KFCX/")
        assert "Public Storage Objects in `gs://gcp-public-data-nexrad-l2`" in result
        assert "KFCX20240501_000000_V06" in result
        assert "1024.0 KB" in result


@pytest.mark.asyncio
async def test_inspect_public_bucket_not_found():
    """Verify inspect_public_bucket handles 404 cleanly."""
    mock_resp = httpx.Response(
        status_code=404,
        text="Not Found",
        request=httpx.Request("GET", "https://storage.googleapis.com/storage/v1/b/non-existent-bucket/o"),
    )

    with patch("httpx.AsyncClient.get", AsyncMock(return_value=mock_resp)):
        result = await inspect_public_bucket("non-existent-bucket")
        assert "was not found or is private" in result
