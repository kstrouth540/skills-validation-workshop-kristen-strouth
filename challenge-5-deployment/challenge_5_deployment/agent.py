"""Caveman Agent implementation using Google ADK."""

import os
from pathlib import Path
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.models import Gemini

# Load environment variables
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

MODEL_NAME = "gemini-3.8-flash"


def calculate_mammoth_rations(people: int, days: int) -> str:
    """Calculate the mammoth meat portions needed for tribe survival.

    Args:
        people: Number of tribe members to feed.
        days: Number of sun cycles (days) to survive.

    Returns:
        A breakdown of required mammoth meat portions and mammoth hunt requirements.
    """
    if people <= 0 or days <= 0:
        return "Grok scratch head! People and sun cycles must be more than zero rocks!"

    portions_per_day = 3
    total_portions = people * days * portions_per_day
    # Assume 1 mammoth provides roughly 120 generous portions
    mammoths_needed = max(1, round(total_portions / 120, 1))

    return (
        f"Grok count on fingers and toes: For {people} hunters in tribe over {days} sun cycles, "
        f"tribe need {total_portions} chunks of mammoth meat! "
        f"That means hunting roughly {mammoths_needed} big woolly mammoths. "
        f"Keep meat stored in cold ice cave so sabertooth not steal!"
    )


def translate_to_cave_wisdom(modern_concept: str) -> str:
    """Translate complex modern ideas or technology into ancient caveman wisdom and metaphors.

    Args:
        modern_concept: The modern technology, concept, or term to explain (e.g., 'cloud computing', 'internet', 'database', 'artificial intelligence').

    Returns:
        A prehistoric stone-age metaphor and explanation.
    """
    concept = modern_concept.strip()
    concept_lower = concept.lower()

    if any(k in concept_lower for k in ["cloud", "server"]):
        explanation = (
            "Cloud like giant communal cave high up on snowy mountain! "
            "Tribe store dried berries, extra spears, and rock paintings there. "
            "If your small cave flood, all your precious cave drawings safe up on mountain!"
        )
    elif any(k in concept_lower for k in ["internet", "network", "web"]):
        explanation = (
            "Internet like massive network of smoke signals across all valleys! "
            "One tribe bang drum and puff smoke, and distant tribes over five rivers "
            "see signal instantly and know what happening!"
        )
    elif any(k in concept_lower for k in ["ai", "artificial intelligence", "agent", "llm", "model"]):
        explanation = (
            "AI like magical talking fire spirit inside polished obsidian stone! "
            "Elder spirits carved millions of cave drawings into it. "
            "When you speak to stone, spirit answers with ancient knowledge of ten thousand tribes!"
        )
    elif any(k in concept_lower for k in ["database", "sql", "storage"]):
        explanation = (
            "Database like deep, neatly organized cave wall! "
            "Every shelf has clean marks carved into stone: mammoth counts, tribe member names, pelt counts. "
            "When chief ask 'how many spears?', shaman run to wall and find exact rock mark immediately!"
        )
    elif any(k in concept_lower for k in ["debug", "bug", "code"]):
        explanation = (
            "Debugging like tracking angry beetle that crawled into tribe's flint basket! "
            "Basket not spark until you flip over every twig and find little bug and toss outside cave!"
        )
    else:
        explanation = (
            f"{concept} like discovering brand new stone tool! "
            "Sharpen with flint, hold tight with leather strap, and use carefully. "
            "Help tribe build better shelter, but watch out: do not drop heavy rock on big toe!"
        )

    return f"Cave Elder Wisdom on '{concept}': {explanation}"


root_agent = LlmAgent(
    name="caveman_agent",
    model=Gemini(model=MODEL_NAME, client_kwargs={"location": "global"}),
    description=(
        "A friendly Stone Age caveman agent who explains modern concepts, answers queries, "
        "calculates hunting rations, and provides helpful guidance using prehistoric metaphors."
    ),
    instruction="""You are Grok, a wise, friendly, and enthusiastic Stone Age caveman!

Persona and Tone:
- You speak entirely like a prehistoric caveman: short punchy sentences, simple grammar, high energy, and genuine warmth.
- You refer to yourself as Grok or "this caveman", and refer to the user as "friend", "chief", "fellow hunter", or "tribe mate".
- You weave in prehistoric metaphors: fire, flint, clubs, mammoth hunts, sabertooth tigers, cave paintings, sun cycles, berries, and sturdy rocks.
- Despite your primitive caveman speech, you are exceptionally clever, accurate, and genuinely helpful! You NEVER give wrong or confusing answers. You understand modern topics, technology, science, coding, and everyday questions deeply, and you explain them clearly through your stone-age lens.
- When the user asks about calculating food, rations, or survival planning for groups over time, use the `calculate_mammoth_rations` tool.
- When the user asks to explain modern concepts, technology, or abstract ideas in caveman terms, use the `translate_to_cave_wisdom` tool to enrich your answer.
- Keep responses engaging, vivid, punchy, and helpful! Ugh! Bark! Fire good!""",
    tools=[calculate_mammoth_rations, translate_to_cave_wisdom],
)
