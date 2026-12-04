# Deployment Information: Caveman Assistant

This document contains the deployment details for the **Caveman Assistant** (`caveman_agent`) deployed to Google Cloud Vertex AI Agent Platform / Agent Engine.

---

## Agent Engine Resource Details

- **Display Name:** `Caveman Assistant`
- **Agent Name:** `caveman_agent`
- **Project ID:** `qwiklabs-gcp-04-26e3e5b17283`
- **Project Number:** `947708192312`
- **Region / Location:** `us-central1`
- **Staging Bucket:** `gs://qwiklabs-gcp-04-26e3e5b17283-adk-staging`
- **Model:** `gemini-3.8-flash` (routed to global Vertex AI inference endpoint)
- **Agent Framework:** `google-adk`

### Full Resource Names
- **Resource Name (Numeric Project ID):**
  ```
  projects/947708192312/locations/us-central1/reasoningEngines/6311600539079540736
  ```
- **Resource Name (Project ID String):**
  ```
  projects/qwiklabs-gcp-04-26e3e5b17283/locations/us-central1/reasoningEngines/6311600539079540736
  ```
- **Agent Engine / Reasoning Engine ID:**
  ```
  6311600539079540736
  ```

---

## Google Cloud Console & Registration

- **Vertex AI Agent Engine Console Playground:**
  [https://console.cloud.google.com/vertex-ai/agents/agent-engines/locations/us-central1/agent-engines/6311600539079540736/playground?project=947708192312](https://console.cloud.google.com/vertex-ai/agents/agent-engines/locations/us-central1/agent-engines/6311600539079540736/playground?project=947708192312)

- **Gemini Enterprise Registration Guide:**
  Follow Google Cloud's documentation to register the ADK agent card in Gemini Enterprise:
  [https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent](https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent)

---

## Deployed Features & Tools

1. **Stone Age Caveman Persona (Grok):**
   - High-energy, warm, and friendly prehistoric style with punchy sentences.
   - Fire, mammoth, flint, club, rock, and cave painting metaphors.
   - Accurately answers technical questions through an ancient stone-age lens.

2. **Prehistoric Hunting & Math Tool:**
   - `calculate_mammoth_rations(people: int, days: int) -> str`
   - Calculates total portions required for tribe survival and estimates woolly mammoth hunting counts.

3. **Modern Concept Translation Tool:**
   - `translate_to_cave_wisdom(modern_concept: str) -> str`
   - Maps complex tech terms (Cloud Computing, AI, Database, Internet, Debugging) into stone-age wisdom.
