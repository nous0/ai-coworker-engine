from app.llm.client import generate_response
from app.orchestration.state import PersonaMemory
import re

def update_affinity(persona_memory: PersonaMemory, user_message: str) -> None:
    # A quick prompt to the LLM to gauge sentiment
    prompt = f"""Analyze the sentiment and politeness of the following user message.
Output ONLY a single integer:
-1 if the message is rude, demanding, or negative.
0 if the message is neutral or factual.
1 if the message is polite, appreciative, or positive.

User message: "{user_message}"
"""
    response = generate_response([{"role": "user", "content": prompt}], mock_fallback=True)
    content = response.content.strip() if response.content else ""
    
    # Try to extract the number
    match = re.search(r'-?1|0', content)
    delta = 0
    if match:
        val = int(match.group())
        # Apply delta (e.g. scale by 5 points)
        delta = val * 5
    
    # Update affinity, bounded 0-100
    persona_memory.affinity = max(0, min(100, persona_memory.affinity + delta))
