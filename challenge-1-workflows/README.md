# Challenge 1: Multi-Agent Research & Refinement Workflow

An autonomous multi-agent system built with Google's **Agent Development Kit (ADK)** and `gemini-3.8-flash`. The system coordinates specialized agents to research, validate, and synthesize polished answers while supporting human-in-the-loop revisions.

---

## Architecture & Agent Hierarchy

The system uses a hierarchical coordinator (`root_agent`) that directs traffic between a sequential pipeline (`research_pipeline`) and a dedicated refinement agent (`refiner_agent`):

```
                        +----------------------+
                        |      root_agent      |
                        |  (Coordinator/Router)|
                        +----------+-----------+
                                   |
             +---------------------+---------------------+
             | [New Research Request]                    | [Revision / Follow-up]
             v                                           v
+----------------------------+                 +----------------------+
|     research_pipeline      |                 |    refiner_agent     |
|      (SequentialAgent)     |                 |      (LlmAgent)      |
+--------------+-------------+                 +----------------------+
               |
  1. researcher_agent (LlmAgent)
  2. validator_agent  (LlmAgent)
  3. refiner_agent    (LlmAgent)
```

### Agents

- **`root_agent` (`LlmAgent`)**: The main coordinator and entry point. Inspects user intent and transfers control via ADK handoffs:
  - Transfers new topics/requests to `research_pipeline`.
  - Transfers follow-up requests, adjustments, or refinement prompts directly to `refiner_agent`.
- **`research_pipeline` (`SequentialAgent`)**: Orchestrates the multi-agent pipeline in strict linear sequence:
  1. `researcher_agent`: Gathers factual information using `google_search` from `google.adk.tools`.
  2. `validator_agent`: Audits findings for accuracy, completeness, and query alignment.
  3. `refiner_agent`: Synthesizes findings and critique into a cohesive final output.
- **`refiner_agent` (`LlmAgent`)**: Produces the formatted final response and asks the user whether the answer is adequate or needs changes. Configured with `disallow_transfer_to_parent=True` so multi-turn sessions always route back through `root_agent`.

---

## Session State Data Flow

Data flows across agents automatically using ADK's shared session state:

```
[User Query]
     │
     ▼
┌──────────────────┐
│ researcher_agent │  ──> output_key="research_findings"
└──────────────────┘
     │
     ▼  reads {research_findings}
┌──────────────────┐
│ validator_agent  │  ──> output_key="validation_report"
└──────────────────┘
     │
     ▼  reads {research_findings} & {validation_report}
┌──────────────────┐
│  refiner_agent   │  ──> output_key="final_response"
└──────────────────┘
```

1. **`research_findings`**: Stored by `researcher_agent` after executing web research.
2. **`validation_report`**: Read as `{research_findings}` by `validator_agent`, evaluated, and saved to state.
3. **`final_response`**: Read as `{research_findings}` and `{validation_report}` by `refiner_agent`, synthesized into a structured answer, and stored to state.

---

## Human-in-the-Loop Follow-up Routing

1. **Adequacy Check**: Every response produced by `refiner_agent` concludes with a check-in:
   > *"Is this response adequate or would you like anything refined?"*
2. **Turn-by-Turn Routing**:
   - If the user confirms satisfaction or asks a completely new question, `root_agent` routes to `research_pipeline`.
   - If the user states the response is inadequate, asks for formatting changes, or requests specific revisions (e.g., *"Focus more on cryptography"*), `root_agent` routes directly to `refiner_agent`.
3. **State Preservation**: When routed to `refiner_agent`, existing `research_findings` and `validation_report` in `session.state` remain intact, allowing the refiner to adjust `final_response` without re-running expensive research or validation steps.

---

## Running the Project

Ensure your virtual environment is active and environment variables (such as `GEMINI_API_KEY`) are set in `challenge_1_workflows/.env`.

### 1. Interactive CLI Mode

Run the agent interactively in your terminal from the `challenge-1-workflows` directory:

```bash
cd challenge-1-workflows
adk run challenge_1_workflows
```

Or run with an immediate prompt:

```bash
adk run challenge_1_workflows "Research the James Webb Space Telescope's latest discoveries"
```

### 2. Web UI Mode

Launch ADK's web interface to visually inspect chat interactions, handoffs, and real-time session state:

```bash
cd challenge-1-workflows
adk web challenge_1_workflows
```

Or from the workspace root:

```bash
.venv/bin/adk web challenge-1-workflows/challenge_1_workflows
```

Open `http://localhost:8000` (or the URL printed in the terminal) in your browser.

---

## Running Tests

Run the test suite using `pytest`:

```bash
.venv/bin/pytest tests/test_workflow.py -v
```
