# Challenge 2: Dual-Grounding Multi-Agent System (RAG + Live Search)

This project implements a dual-grounding multi-agent system built with Google's **Agent Development Kit (ADK)** and `gemini-3.8-flash`.

The system intelligently routes and synthesizes queries across two distinct grounding sources:
1. **Private Pokémon Datastore (RAG)**: Official Pokédex base stats, types, abilities, moves, and evolutions.
2. **Google Search (Live Web)**: Real-time tournament results, game patch notes, competitive tier lists, and general current events.

## Case Study Example
This particular case study covers searching for Pokemon information that you may find in places like a "Pokedex". 
This is useful for professional Nuzlocke and Championship Tournament players. Such a tool could be used to quickly prompt mid-gameplay for Pokemon information that may change the outcome of an entire Nuzlocke run or tournament match.

Data for the poke-api-rag-ds_1796317562828 comes from the pokeapi github repo: https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv

---

## Architecture Overview

```
                      +---------------------------------------+
                      |              User Query               |
                      +---------------------------------------+
                                          |
                                          v
                      +---------------------------------------+
                      |              root_agent               |
                      |        (Coordinator & Router)         |
                      +---------------------------------------+
                                    /           \
                 AgentTool(pokemon_rag_agent)    AgentTool(web_search_agent)
                                  /               \
                                 v                 v
           +---------------------------+     +--------------------------+
           |     pokemon_rag_agent     |     |     web_search_agent     |
           |   (VertexAiSearchTool)    |     |     (google_search)      |
           +---------------------------+     +--------------------------+
                         |                                 |
                         v                                 v
          [Private PokeAPI Datastore]              [Live Google Search]
          (Vertex AI Search Datastore)             (Real-time Web Grounding)
```

---

## Why `AgentTool`?

Under Gemini and Vertex AI grounding constraints, an individual agent cannot directly bind multiple built-in grounding tools (such as combining `VertexAiSearchTool` and `google_search` on the same `LlmAgent`). 

To resolve this limitation cleanly and maintain clean separation of concerns:
- **`pokemon_rag_agent`** is configured *exclusively* with `VertexAiSearchTool`.
- **`web_search_agent`** is configured *exclusively* with `google_search`.
- **`root_agent`** wraps each specialized sub-agent inside `AgentTool(agent=...)`.

This gives `root_agent` function-calling access to both grounded specialists as callable tools, allowing it to invoke one, the other, or both concurrently for comparative analysis.

---

## Agent Specifications

### 1. `pokemon_rag_agent` (`LlmAgent`)
- **Model**: `gemini-3.8-flash`
- **Tool**: `VertexAiSearchTool(data_store_id=full_datastore_id)`
- **Role**: Answers questions about Pokémon base stats, types, abilities, moves, and Pokédex data. Clearly states when an entry or stat is not found in the datastore without hallucinating.

### 2. `web_search_agent` (`LlmAgent`)
- **Model**: `gemini-3.8-flash`
- **Tool**: `google_search`
- **Role**: Searches Google for live, up-to-date public information such as recent tournaments (VGC, Pokémon World Championships), release news, competitive tier lists, and topics outside the local Pokédex.

### 3. `root_agent` (`LlmAgent`)
- **Model**: `gemini-3.8-flash`
- **Tools**: `[AgentTool(agent=pokemon_rag_agent), AgentTool(agent=web_search_agent)]`
- **Role**: Master coordinator. Dispatches queries based on user intent:
  - **Pokédex lookups**: Calls `pokemon_rag_agent`.
  - **Live news / current events**: Calls `web_search_agent`.
  - **Comparisons**: Calls both agents and synthesizes a unified comparative response.

---

## Configuration & Environment Variables

The datastore resource path is constructed dynamically from `.env`:
`projects/{GOOGLE_CLOUD_PROJECT}/locations/{DATA_STORE_LOCATION}/collections/default_collection/dataStores/{DATA_STORE_ID}`

```ini
GOOGLE_GENAI_USE_VERTEXAI=True
GOOGLE_CLOUD_PROJECT=<PROJECT ID>
GOOGLE_CLOUD_LOCATION=global
DATA_STORE_ID=poke-api-rag-ds_1796317562828
DATA_STORE_LOCATION=global
```

---

## Running the Project

### 1. Run Automated Pytest Suite
To verify agent loading, tool declarations, and query routing:

```bash
# Run tests from repository root
.venv/bin/pytest tests/test_rag_agent.py -v
```

### 2. Run via ADK CLI (Terminal Interactive Mode)

```bash
cd challenge-2-rag
.venv/bin/adk run challenge_2_rag
```

### 3. Run via ADK Web UI (Browser Visual Inspection)

```bash
cd challenge-2-rag
.venv/bin/adk web challenge_2_rag
```

Open your browser at `http://127.0.0.1:8000` to interact with the agent, inspect tool calls, and view grounding citations.

---

## Sample Queries to Try in Web UI

- **Pokédex RAG Lookup**:
  > *"What are Pikachu's base stats, abilities, and type in the Pokédex?"*
  *(Routes to `pokemon_rag_agent` via `VertexAiSearchTool`)*

- **Live Tournament News**:
  > *"Who won the recent 2026 Pokémon World Championships tournament?"*
  *(Routes to `web_search_agent` via `google_search`)*

- **Dual-Grounding Comparison**:
  > *"Look up Charizard's base stats in our private datastore, then search online to see how it performed in recent competitive tournaments."*
  *(Invokes both `pokemon_rag_agent` and `web_search_agent`, then synthesizes a comparison)*
