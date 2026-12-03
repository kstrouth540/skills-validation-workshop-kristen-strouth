"""Dual-grounding multi-agent system for Pokemon intelligence and web search."""

import os
from pathlib import Path
from dotenv import load_dotenv

from google.adk.agents import LlmAgent
from google.adk.tools import VertexAiSearchTool, google_search
from google.adk.tools.agent_tool import AgentTool

# Load environment variables from the local .env file
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

MODEL_NAME = "gemini-3.8-flash"

# 1. Full Datastore Resource Path
project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "")
data_store_location = os.getenv("DATA_STORE_LOCATION", "global")
data_store_id = os.getenv("DATA_STORE_ID", "poke-api-rag-ds_1796317562828")

full_datastore_id = (
    f"projects/{project_id}/locations/{data_store_location}/"
    f"collections/default_collection/dataStores/{data_store_id}"
)

# 2. Pokemon RAG Agent
pokemon_rag_agent = LlmAgent(
    name="pokemon_rag_agent",
    model=MODEL_NAME,
    description=(
        "Specialized agent for retrieving and answering questions about Pokemon "
        "stats, types, abilities, moves, and official Pokedex data from the "
        "private PokeAPI datastore."
    ),
    instruction="""You are a specialized Pokemon data specialist with access to the private PokeAPI datastore.
Your primary role is to answer questions about Pokemon base stats, types, abilities, moves, evolutions, and official Pokedex information.

Guidelines:
1. Always use the Vertex AI Search datastore tool to ground your answers in factual data from the private PokeAPI datastore.
2. Provide accurate, structured, and factual summaries of Pokemon data.
3. If the requested information or Pokemon is not found in the datastore, clearly and explicitly state that the information was not found in the datastore. Do not fabricate or hallucinate stats or details.""",
    tools=[VertexAiSearchTool(data_store_id=full_datastore_id)],
)

# 3. Web Search Agent
web_search_agent = LlmAgent(
    name="web_search_agent",
    model=MODEL_NAME,
    description=(
        "Specialized agent for searching Google for live, up-to-date public information "
        "such as recent Pokemon tournaments, competitive meta, game release news, "
        "and general topics not found in the local Pokedex datastore."
    ),
    instruction="""You are a live web research specialist for Pokemon current events, competitive gaming, and general news.
Your role is to search Google for live, up-to-date public information about Pokemon.

Guidelines:
1. Use the google_search tool to look up recent tournaments (e.g., VGC, Pokemon World Championships), competitive tier lists, game patch notes, release announcements, merchandise, anime, or general topics.
2. Summarize recent news and events clearly with dates, context, and factual findings.
3. Clearly present findings from live web sources.""",
    tools=[google_search],
)

# 4. Root Coordinator Agent
root_agent = LlmAgent(
    name="root_agent",
    model=MODEL_NAME,
    description=(
        "Master coordinator and routing agent for Pokemon intelligence. "
        "Dispatches queries to pokemon_rag_agent for internal Pokedex dataset data, "
        "to web_search_agent for live external news/tournaments, or coordinates both "
        "to compare internal Pokemon stats with live external information."
    ),
    instruction="""You are the master coordinator for Pokemon intelligence.
You have access to two specialized tools:
1. `pokemon_rag_agent`: Accesses the private PokeAPI datastore for official Pokedex data, base stats, types, abilities, moves, and evolutions.
2. `web_search_agent`: Accesses Google Search for live, real-time public information such as recent tournaments, competitive meta, release news, and community events.

Routing Guidelines:
1. Pokedex / Internal Dataset Queries:
   When the user asks about Pokemon base stats, types, moves, abilities, or Pokedex entries, call `pokemon_rag_agent`.
2. Live / Current Events / External Queries:
   When the user asks about recent tournament results, championship winners, competitive usage trends, game updates, or topics outside the static Pokedex datastore, call `web_search_agent`.
3. Comparative / Dual-Grounding Queries:
   When the user asks to compare private Pokedex data against live external information (e.g., comparing a Pokemon's base stats with its performance or usage in recent competitive tournaments), invoke both `pokemon_rag_agent` and `web_search_agent`, and synthesize the findings into a cohesive, well-structured response.

Always provide clear, well-structured, and helpful responses.""",
    tools=[
        AgentTool(agent=pokemon_rag_agent),
        AgentTool(agent=web_search_agent),
    ],
)
