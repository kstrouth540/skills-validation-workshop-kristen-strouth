"""Smoke test for caveman_agent using InMemoryRunner."""

import asyncio
import sys
from pathlib import Path

# Add project directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from google.adk.runners import InMemoryRunner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, Part

from challenge_5_deployment.agent import root_agent


async def run_smoke_test():
    print(f"Initializing smoke test for agent: '{root_agent.name}' (model: {root_agent.model.model if hasattr(root_agent.model, 'model') else root_agent.model})")
    session_service = InMemorySessionService()
    runner = InMemoryRunner(agent=root_agent)
    runner.session_service = session_service

    user_id = "tribe_mate_1"
    session = await session_service.create_session(
        app_name=runner.app_name,
        user_id=user_id,
    )
    session_id = session.id

    prompts = [
        "Hello there! Who are you and how do you make fire?",
        "We have 10 hunters going on a winter expedition for 4 days. How much food do we need?",
        "Can you explain what cloud computing is?",
    ]

    for idx, prompt_text in enumerate(prompts, start=1):
        print(f"\n==================================================")
        print(f"Turn {idx} User Prompt: {prompt_text}")
        print(f"==================================================")
        message = Content(
            role="user",
            parts=[Part(text=prompt_text)],
        )

        agent_responses = []
        async for event in runner.run_async(
            session_id=session_id,
            user_id=user_id,
            new_message=message,
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if hasattr(part, "text") and part.text:
                        agent_responses.append(part.text)
                    elif hasattr(part, "function_call") and part.function_call:
                        print(f"-> [Tool Invoked]: {part.function_call.name}({part.function_call.args})")
                    elif hasattr(part, "function_response") and part.function_response:
                        print(f"<- [Tool Result]: {part.function_response.response}")

        full_reply = "".join(agent_responses).strip()
        print(f"\n[Grok Caveman Agent Response]:\n{full_reply}\n")


if __name__ == "__main__":
    asyncio.run(run_smoke_test())
