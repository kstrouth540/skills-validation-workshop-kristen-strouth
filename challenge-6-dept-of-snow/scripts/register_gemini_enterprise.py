#!/usr/bin/env python3
"""
Register an ADK reasoningEngine on Vertex AI Agent Engine with Gemini Enterprise (Discovery Engine).

Usage:
    # List existing apps:
    python scripts/register_gemini_enterprise.py

    # Register reasoningEngine into a specific Gemini Enterprise app:
    python scripts/register_gemini_enterprise.py --app-id <ENGINE_ID>

    # Provide custom reasoning engine or project:
    python scripts/register_gemini_enterprise.py --app-id <ENGINE_ID> \
        --reasoning-engine "projects/947708192312/locations/us-central1/reasoningEngines/2537443313854709760"
"""

import argparse
import json
import os
import sys
import google.auth
from google.auth.transport.requests import AuthorizedSession

DEFAULT_PROJECT = "qwiklabs-gcp-03-7c7fe831ef70"
DEFAULT_LOCATION = "us"
DEFAULT_REASONING_ENGINE = (
    "projects/150100723870/locations/us-central1/reasoningEngines/8905920215049568256"
)
DEFAULT_DISPLAY_NAME = "Alaska Department of Snow (ADS) Assistant"
DEFAULT_DESCRIPTION = (
    "Alaska Department of Snow (ADS) Operations Commander with ADS Policy RAG grounding, "
    "real-time weather alerts via Google Search, OSRM highway routing, and live plow telemetry & dispatch."
)


def get_authorized_session():
    credentials, project_id = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    session = AuthorizedSession(credentials)
    return session, project_id or DEFAULT_PROJECT


def get_endpoint_prefix(location: str) -> str:
    if location == "global":
        return "https://discoveryengine.googleapis.com"
    return f"https://{location}-discoveryengine.googleapis.com"


def list_engines(session: AuthorizedSession, project: str, location: str = DEFAULT_LOCATION):
    base = get_endpoint_prefix(location)
    url = f"{base}/v1alpha/projects/{project}/locations/{location}/collections/default_collection/engines"
    print(f"Listing Gemini Enterprise apps (engines) for project: {project}, location: {location}...")
    resp = session.get(url)
    if resp.status_code != 200:
        print(f"Error ({resp.status_code}): {resp.text}")
        return []
    data = resp.json()
    engines = data.get("engines", [])
    return engines


def list_agents(session: AuthorizedSession, project: str, engine_id: str, location: str = DEFAULT_LOCATION):
    base = get_endpoint_prefix(location)
    url = f"{base}/v1alpha/projects/{project}/locations/{location}/collections/default_collection/engines/{engine_id}/assistants/default_assistant/agents"
    resp = session.get(url)
    if resp.status_code == 200:
        return resp.json().get("agents", [])
    elif resp.status_code == 404:
        return []
    else:
        print(f"Notice fetching agents ({resp.status_code}): {resp.text}")
        return []


def register_agent(
    session: AuthorizedSession,
    project: str,
    engine_id: str,
    reasoning_engine_resource: str,
    display_name: str,
    description: str,
    location: str = DEFAULT_LOCATION,
):
    base = get_endpoint_prefix(location)
    url = f"{base}/v1alpha/projects/{project}/locations/{location}/collections/default_collection/engines/{engine_id}/assistants/default_assistant/agents"
    payload = {
        "displayName": display_name,
        "description": description,
        "adkAgentDefinition": {
            "provisionedReasoningEngine": {
                "reasoningEngine": reasoning_engine_resource
            }
        },
    }

    print(f"\nRegistering agent into engine '{engine_id}'...")
    print(f"POST {url}")
    print(json.dumps(payload, indent=2))

    resp = session.post(url, json=payload)
    print(f"Response status: {resp.status_code}")
    try:
        data = resp.json()
        print(json.dumps(data, indent=2))
        return resp.status_code, data
    except Exception:
        print(resp.text)
        return resp.status_code, resp.text


def main():
    parser = argparse.ArgumentParser(
        description="List and register Vertex AI Agent Engines in Gemini Enterprise"
    )
    parser.add_argument("--project", default=DEFAULT_PROJECT, help="Google Cloud Project ID")
    parser.add_argument("--location", default=DEFAULT_LOCATION, help="Discovery Engine collection location (default: global)")
    parser.add_argument("--app-id", default=os.getenv("GEMINI_ENTERPRISE_APP_ID"), help="Gemini Enterprise Engine / App ID")
    parser.add_argument(
        "--reasoning-engine",
        default=DEFAULT_REASONING_ENGINE,
        help="Full resource path of the Reasoning Engine",
    )
    parser.add_argument(
        "--display-name",
        default=DEFAULT_DISPLAY_NAME,
        help="Agent display name",
    )
    parser.add_argument(
        "--description",
        default=DEFAULT_DESCRIPTION,
        help="Agent description",
    )

    args = parser.parse_args()
    session, detected_project = get_authorized_session()
    project = args.project or detected_project

    engines = list_engines(session, project, args.location)

    if not engines:
        print("\n[!] No existing Gemini Enterprise engines found in project.")
        print("To create one, visit the Google Cloud Console:")
        print(f"  https://console.cloud.google.com/gen-app-builder/engines?project={project}")
        print("Click '+ Create App' -> Select 'Search & Chat' or 'Chat' -> Location 'global'.")
    else:
        print(f"\nFound {len(engines)} Gemini Enterprise app(s):")
        for eng in engines:
            name = eng.get("name", "")
            app_id = name.split("/")[-1] if "/" in name else name
            disp_name = eng.get("displayName", "Unnamed")
            solution_type = eng.get("solutionType", "Unknown")
            print(f" - App ID: {app_id} | Name: {disp_name} | Solution: {solution_type}")
            print(f"   Resource: {name}")

    if args.app_id:
        print(f"\nTarget Gemini Enterprise App ID provided: {args.app_id}")
        code, resp = register_agent(
            session=session,
            project=project,
            engine_id=args.app_id,
            reasoning_engine_resource=args.reasoning_engine,
            display_name=args.display_name,
            description=args.description,
            location=args.location,
        )
        if code in (200, 201):
            print("\n[SUCCESS] Agent registered successfully with Gemini Enterprise!")
        else:
            print("\n[FAILURE] Registration returned an error.")
    else:
        print("\nNote: To register your agent, re-run with --app-id <ENGINE_ID>:")
        print(f"  python scripts/register_gemini_enterprise.py --app-id <ENGINE_ID>")


if __name__ == "__main__":
    main()
