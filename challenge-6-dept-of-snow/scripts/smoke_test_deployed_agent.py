#!/usr/bin/env python3
"""
Live smoke test for the deployed Alaska Department of Snow (ADS) Reasoning Engine on Vertex AI Agent Engine.
"""

import sys
import os
import vertexai
from vertexai.preview import reasoning_engines

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-04-26e3e5b17283")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
REASONING_ENGINE_RESOURCE = os.getenv(
    "REASONING_ENGINE_RESOURCE",
    "projects/947708192312/locations/us-central1/reasoningEngines/2537443313854709760"
)

def test_live_reasoning_engine():
    print(f"Initializing Vertex AI SDK for project: {PROJECT_ID}, location: {LOCATION}...")
    vertexai.init(project=PROJECT_ID, location=LOCATION)

    print(f"Connecting to deployed Reasoning Engine: {REASONING_ENGINE_RESOURCE}...")
    remote_agent = reasoning_engines.ReasoningEngine(REASONING_ENGINE_RESOURCE)
    print(f"Connected! Display Name: {remote_agent.display_name}")

    query = (
        "What is the Snow Emergency Tier for a storm with 14 inches of snow, "
        "and what is the bare pavement clearance SLA for Priority 1 highways?"
    )
    print(f"\nSending test query:\n\"{query}\"\n")

    try:
        response = remote_agent.query(message=query)
        print(f"Response received from deployed Reasoning Engine:\n")
        print(response)
    except Exception as e:
        print(f"Query returned error or stream format: {e}")
        # Try stream_query if supported
        try:
            print("\nAttempting stream_query...")
            for chunk in remote_agent.stream_query(message=query):
                print(chunk, end="", flush=True)
            print()
        except Exception as e2:
            print(f"stream_query failed: {e2}")

if __name__ == "__main__":
    test_live_reasoning_engine()
