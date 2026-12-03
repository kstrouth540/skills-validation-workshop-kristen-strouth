"""Google Cloud Public Datasets MCP Server (FastMCP).

Exposes tools to discover, inspect, and retrieve metadata and objects from Google Cloud
Public Storage repositories (e.g. NOAA NEXRAD Level-II weather radar, Landsat satellite
imagery, USGS climate datasets, and COVID-19 open data) over stdio transport.
"""

import os
from typing import Optional
import httpx
from mcp.server.fastmcp import FastMCP
import google.auth
import google.auth.transport.requests

mcp = FastMCP("google-cloud-public-data-server")

# Curated catalog of Google Cloud public datasets
PUBLIC_DATASETS = {
    "noaa_nexrad": {
        "bucket": "gcp-public-data-nexrad-l2",
        "description": "NOAA Next Generation Weather Radar (NEXRAD) Level II real-time and historical radar archives.",
        "category": "Weather & Radar",
        "sample_prefix": "2024/05/01/KFCX/",
    },
    "noaa_goes": {
        "bucket": "gcp-public-data-goes-16",
        "description": "NOAA Geostationary Operational Environmental Satellite (GOES-16/17) atmospheric imagery.",
        "category": "Atmospheric Science & Satellite",
        "sample_prefix": "ABI-L2-CMIPF/2024/001/",
    },
    "landsat": {
        "bucket": "gcp-public-data-landsat",
        "description": "USGS/NASA Landsat satellite imagery collection for environmental and geospatial monitoring.",
        "category": "Geospatial & Earth Observation",
        "sample_prefix": "LC08/01/001/001/",
    },
    "covid19_open_data": {
        "bucket": "covid19-open-data",
        "description": "Google Health global COVID-19 epidemiological, demographic, and hospital dataset.",
        "category": "Public Health & Epidemiology",
        "sample_prefix": "v3/",
    },
    "broad_genomics": {
        "bucket": "gcp-public-data--broad-references",
        "description": "Broad Institute public reference genomes and genomic data bundles.",
        "category": "Life Sciences & Genomics",
        "sample_prefix": "hg38/v0/",
    },
}


def _get_auth_headers() -> dict[str, str]:
    """Retrieves Google Cloud authorization headers if credentials are available."""
    headers = {}
    try:
        credentials, _ = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        if not credentials.valid:
            credentials.refresh(google.auth.transport.requests.Request())
        if credentials.token:
            headers["Authorization"] = f"Bearer {credentials.token}"
    except Exception:
        # Public GCP buckets allow anonymous access
        pass
    return headers


@mcp.tool()
async def list_public_datasets() -> str:
    """Lists curated Google Cloud public datasets available for immediate exploration.

    Returns a catalog of dataset keys, categories, descriptions, and GCS bucket URIs.
    """
    lines = ["Available Google Cloud Public Datasets on GCS:"]
    for key, info in PUBLIC_DATASETS.items():
        lines.append(
            f"- Key: `{key}` | Category: {info['category']} | Bucket: `gs://{info['bucket']}`\n"
            f"  Description: {info['description']}\n"
            f"  Suggested Prefix: `{info['sample_prefix']}`"
        )
    return "\n\n".join(lines)


@mcp.tool()
async def inspect_public_bucket(
    bucket_name: str,
    prefix: str = "",
    max_results: int = 10,
) -> str:
    """Inspects objects, file sizes, and timestamps within a Google Cloud Public Storage bucket.

    Args:
        bucket_name: Name of the Google Cloud public bucket (e.g. 'gcp-public-data-nexrad-l2', 'covid19-open-data').
        prefix: Optional folder/directory prefix to filter objects (e.g. '2024/05/01/').
        max_results: Maximum number of objects to list (default: 10, max: 50).

    Returns:
        Formatted listing of matching storage objects with sizes and modification timestamps.
    """
    # Clean bucket name in case user passed gs:// prefix
    clean_bucket = bucket_name.removeprefix("gs://").strip().strip("/")
    url = f"https://storage.googleapis.com/storage/v1/b/{clean_bucket}/o"
    params = {"maxResults": min(max(1, max_results), 50)}
    if prefix:
        params["prefix"] = prefix

    headers = _get_auth_headers()

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params, headers=headers)
            if resp.status_code == 404:
                return f"Error: Public bucket gs://{clean_bucket} was not found or is private."
            if resp.status_code != 200:
                return f"Error accessing gs://{clean_bucket}: HTTP {resp.status_code} - {resp.text}"

            data = resp.json()
            items = data.get("items", [])
            prefixes = data.get("prefixes", [])

            if not items and not prefixes:
                return f"No objects found in gs://{clean_bucket} matching prefix '{prefix}'."

            output = [f"Public Storage Objects in `gs://{clean_bucket}` (Prefix: '{prefix}'):"]
            for folder in prefixes:
                output.append(f"📁 [Folder] {folder}")
            for item in items:
                name = item.get("name", "unknown")
                size_bytes = int(item.get("size", 0))
                size_kb = round(size_bytes / 1024, 2)
                updated = item.get("updated", "unknown")
                output.append(f"📄 {name} ({size_kb} KB, Updated: {updated})")

            return "\n".join(output)
    except Exception as e:
        return f"Exception querying Google Cloud Storage API: {str(e)}"


@mcp.tool()
async def get_dataset_details(dataset_key: str) -> str:
    """Retrieves metadata and usage details for a specific Google Cloud public dataset.

    Args:
        dataset_key: The key of the dataset (e.g. 'noaa_nexrad', 'noaa_goes', 'landsat', 'covid19_open_data').

    Returns:
        Detailed dataset metadata, bucket location, category, and access instructions.
    """
    info = PUBLIC_DATASETS.get(dataset_key.lower().strip())
    if not info:
        available = ", ".join(f"`{k}`" for k in PUBLIC_DATASETS.keys())
        return f"Unknown dataset key '{dataset_key}'. Available keys: {available}."

    return (
        f"Google Cloud Public Dataset: {dataset_key}\n"
        f"Category: {info['category']}\n"
        f"GCS Bucket: gs://{info['bucket']}\n"
        f"Description: {info['description']}\n"
        f"Sample Search Prefix: {info['sample_prefix']}\n"
        f"Access Type: Public Read (Anonymous & Authenticated GCP Access)"
    )


if __name__ == "__main__":
    mcp.run()
