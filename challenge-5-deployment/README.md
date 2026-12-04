# Challenge 5: Vertex AI Agent Engine Deployment & Gemini Enterprise Registration

This module packages and deploys a custom Stone Age Caveman Assistant (`caveman_agent` powered by Google ADK and `gemini-3.8-flash`) to **Vertex AI Agent Engine (Agent Platform)** and integrates it with **Gemini Enterprise**.

---

## 1. Deployed Agent Details

- **Agent Name:** `caveman_agent`
- **Display Name:** `Caveman Assistant`
- **Model:** `gemini-3.8-flash` (Vertex AI global endpoint)
- **GCP Project ID:** `qwiklabs-gcp-04-26e3e5b17283`
- **GCP Project Number:** `947708192312`
- **Region:** `us-central1`
- **Agent Engine Resource Path:**
  ```text
  projects/947708192312/locations/us-central1/reasoningEngines/6311600539079540736
  ```
- **Console Playground:**
  [Vertex AI Agent Engines Playground](https://console.cloud.google.com/vertex-ai/agents/agent-engines/locations/us-central1/agent-engines/6311600539079540736/playground?project=947708192312)
- **Built-in Tools:**
  - `calculate_mammoth_rations(people: int, days: int) -> str`
  - `translate_to_cave_wisdom(modern_concept: str) -> str`

---

## 2. Gemini Enterprise Step-by-Step Console Guide

Follow these exact click-by-click instructions in the Google Cloud Console to create your Gemini Enterprise App and add the deployed Caveman Assistant.

### Part A: Create the Gemini Enterprise App

1. Open the Google Cloud Console for project `qwiklabs-gcp-04-26e3e5b17283`:
   👉 [Google Cloud Console - Gemini Enterprise](https://console.cloud.google.com/gen-app-builder/engines?project=qwiklabs-gcp-04-26e3e5b17283)
2. In the top navigation search bar or left hamburger menu, navigate to **Gemini Enterprise > Apps** (or **Search & Conversation > Apps**).
3. Click **+ Create App** (or **Create a new app**).
4. Select the app type: **Search & chat** (or **Chat**).
5. Configure the app settings:
   - **App name:** `Caveman Enterprise Assistant`
   - **Company or organization name:** `Skills Validation Workshop` (or your preferred name)
   - **Location:** Select **`global`**
6. Click **Create** (or **Next** / **Finish**). The app engine will be created and assigned an `APP_ID`.

---

### Part B: Add the Deployed Agent (Custom Agent via Agent Runtime)

1. Open your newly created app from the **Apps** list.
2. In the left navigation menu under your app, click **Agents**.
3. Click **+ Add agent** (or **Add an existing agent**).
4. Choose **Custom agent via Agent Runtime** (or **Vertex AI Agent Engine / Reasoning Engine**).
5. Fill in the agent details:
   - **Agent Name / Display Name:** `Caveman Assistant`
   - **Description:** `Stone Age caveman assistant powered by ADK and gemini-3.8-flash`
   - **Reasoning Engine Resource Path:**
     ```text
     projects/947708192312/locations/us-central1/reasoningEngines/6311600539079540736
     ```
6. Click **Save** / **Add Agent**.

---

### Part C: Register via Automation Script (Alternative to Console UI)

Once your app is created in the Console, you can register the agent automatically from your terminal using:

```bash
# List all apps and discover your APP_ID:
python scripts/register_gemini_enterprise.py

# Register the Caveman agent into the app:
python scripts/register_gemini_enterprise.py --app-id <YOUR_APP_ID>
```

---

### Part D: Open Web App & Verify

1. In the Gemini Enterprise Console under your app, click **Web app** (or **Preview** / **Test app** link in the upper right).
2. Ensure **Caveman Assistant** is toggled on / enabled for the chat session.
3. Test with the following prompts to verify both persona and tool execution:

#### Test Prompt 1: Caveman Persona & Identity
> **User:** *"Hello! Who are you, and what do you do?"*  
> **Expected Caveman Response:** Grok introduces himself with enthusiasm, speaking in punchy caveman phrasing about fire, caves, mammoth hunting, and helping the clan solve problems.

#### Test Prompt 2: Tool Execution (`calculate_mammoth_rations`)
> **User:** *"We have a clan of 8 hunters leaving for a 5-day journey. How many mammoth rations and provisions do we need?"*  
> **Expected Behavior:** Agent automatically invokes `calculate_mammoth_rations(people=8, days=5)` and reports:
> - Total rations needed: 40
> - Recommended mammoth portions: 4 mammoth haunches / dried slabs
> - Caveman advice on salting meat, carrying water skins, and guarding supplies from sabertooth tigers.

#### Test Prompt 3: Tool Execution (`translate_to_cave_wisdom`)
> **User:** *"Can you explain cloud computing to me?"*  
> **Expected Behavior:** Agent calls `translate_to_cave_wisdom(modern_concept="cloud computing")` and explains cloud servers as *"Big magic mountain cave where many tribes store tools, skins, and drawings on walls far away..."*.

---

## 3. Local Development & Deployment Reference

### Virtual Environment Setup
```bash
cd challenge-5-deployment
python3 -m venv .venv
.venv/bin/pip install google-adk google-cloud-aiplatform[adk,agent_engines]
```

### Local Testing
```bash
.venv/bin/python -c "
import asyncio
from challenge_5_deployment.agent import root_agent
from google.adk.runners import InMemoryRunner

async def test():
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(user_id='test', app_name='test')
    res = await runner.run_async(session_id=session.id, user_id='test', message='Calculate mammoth rations for 6 people for 3 days')
    print(res)

asyncio.run(test())
"
```

### Vertex AI Agent Engine Deployment Command
```bash
.venv/bin/adk deploy agent_engine \
  --project="qwiklabs-gcp-04-26e3e5b17283" \
  --region="us-central1" \
  --staging_bucket="gs://qwiklabs-gcp-04-26e3e5b17283-adk-staging" \
  --display_name="Caveman Assistant" \
  challenge_5_deployment
```
