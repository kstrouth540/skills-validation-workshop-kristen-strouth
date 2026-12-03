"""Multi-agent research and refinement workflow using Google ADK."""

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools import google_search

MODEL_NAME = "gemini-3.8-flash"

# 1. Researcher Agent
researcher_agent = LlmAgent(
    name="researcher_agent",
    model=MODEL_NAME,
    description=(
        "Researches the user's topic or query using Google Search. "
        "Gathers comprehensive facts, data points, and context."
    ),
    instruction="""You are an expert research specialist.
Your role is to thoroughly investigate and research the user's query or topic.
Use the google_search tool to find accurate, up-to-date, and authoritative information.
Summarize your findings clearly with relevant facts, key context, and sources.
Focus on providing comprehensive, factual information that directly addresses the user's prompt.
Do not omit important nuances or differing viewpoints.""",
    tools=[google_search],
    output_key="research_findings",
)

# 2. Validator Agent
validator_agent = LlmAgent(
    name="validator_agent",
    model=MODEL_NAME,
    description=(
        "Audits research findings for accuracy, completeness, and alignment "
        "with the user's original query. Produces an analytical validation report."
    ),
    instruction="""You are a critical quality auditor and fact-checking validator.
Your role is to evaluate the research findings stored in session state:

<research_findings>
{research_findings}
</research_findings>

Perform a rigorous evaluation covering:
1. Accuracy: Are claims supported and logically consistent? Note any questionable assertions.
2. Completeness: Did the research cover all critical aspects of the user's inquiry? Identify any gaps or omitted perspectives.
3. Query Alignment: Does the research directly and comprehensively address what the user actually asked?

Produce an actionable validation report detailing strengths, weaknesses, verified facts, and specific suggestions for improvement.""",
    output_key="validation_report",
)

# 3. Refiner Agent
refiner_agent = LlmAgent(
    name="refiner_agent",
    model=MODEL_NAME,
    description=(
        "Synthesizes research findings and validation critique into a polished, structured "
        "final response. Also handles direct follow-up requests and revisions from the user."
    ),
    instruction="""You are an editorial specialist and master communicator.
Your role is to synthesize the research findings and validation report into a cohesive, polished, well-structured final answer.

Consult the data in session state:
<research_findings>
{research_findings}
</research_findings>

<validation_report>
{validation_report}
</validation_report>

Guidelines for your response:
1. Integrate the strengths of the research findings while addressing any criticisms, corrections, or gaps noted in the validation report.
2. Structure your answer logically with clear headings, bullet points, and clean formatting.
3. If handling a follow-up turn where the user asked for revisions or deemed the output inadequate, adjust the response according to the user's specific feedback and instructions.
4. Always conclude your response by politely asking the user whether the response is adequate or if they would like anything refined or changed.""",
    output_key="final_response",
    disallow_transfer_to_parent=True,
)

# 4. Sequential Research Pipeline
research_pipeline = SequentialAgent(
    name="research_pipeline",
    description=(
        "A sequential workflow executing researcher_agent, validator_agent, and refiner_agent in order. "
        "Use this pipeline for any new research request, inquiry, or topic that has not yet been processed."
    ),
    sub_agents=[researcher_agent, validator_agent],
)

# 5. Root Coordinator Agent
root_agent = LlmAgent(
    name="root_agent",
    model=MODEL_NAME,
    description=(
        "Main coordinator and router agent. Determines whether to route incoming messages to "
        "research_pipeline for initial research, or to refiner_agent for revisions and follow-ups."
    ),
    instruction="""You are the master coordinator and routing agent.
Your primary responsibility is to analyze the conversation and route the user's request to the appropriate agent:

1. New Requests / Topics:
   If the user asks a new question, submits a new topic for investigation, or starts a new research task, transfer control to `research_pipeline`.

2. Follow-Up / Revisions / Critiques:
   If the user indicates that the previous response was inadequate, asks for adjustments, requests formatting changes, or asks to refine/expand on the existing output, transfer control directly to `refiner_agent`.

Never attempt to answer research or refinement questions yourself—always delegate to `research_pipeline` or `refiner_agent`.""",
    sub_agents=[research_pipeline, refiner_agent],
)

# Add refiner_agent to research_pipeline sequence so pipeline runs all three steps in order
research_pipeline.sub_agents.append(refiner_agent)
