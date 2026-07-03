import json
import random

def simulate_ab_test(variant_a_description: str, variant_b_description: str, audience_segment: str) -> str:
    """Simulates an A/B test between two variants and provides an explanation."""
    # Basic keyword scoring for weighted randomness
    keywords = ["vision", "passion", "trust", "entrepreneurship", "tầm nhìn", "đam mê", "niềm tin", "khởi nghiệp"]
    
    score_a = sum(1 for kw in keywords if kw in variant_a_description.lower())
    score_b = sum(1 for kw in keywords if kw in variant_b_description.lower())
    
    # Calculate CTR and Engagement with some randomness but weighted by score
    base_ctr = random.uniform(2.0, 5.0)
    base_eng = random.uniform(1.0, 3.0)
    
    ctr_a = round(base_ctr + (score_a * 0.5) + random.uniform(-0.5, 0.5), 2)
    ctr_b = round(base_ctr + (score_b * 0.5) + random.uniform(-0.5, 0.5), 2)
    
    eng_a = round(base_eng + (score_a * 0.3) + random.uniform(-0.2, 0.2), 2)
    eng_b = round(base_eng + (score_b * 0.3) + random.uniform(-0.2, 0.2), 2)
    
    # Ensure they are non-negative
    ctr_a, ctr_b = max(0.1, ctr_a), max(0.1, ctr_b)
    eng_a, eng_b = max(0.1, eng_a), max(0.1, eng_b)
    
    winner = "A" if (ctr_a + eng_a) > (ctr_b + eng_b) else "B"
    winner_desc = variant_a_description if winner == "A" else variant_b_description
    
    reasoning = (
        f"Variant {winner} performed better in the simulation for the '{audience_segment}' segment. "
        f"This is likely because '{winner_desc}' resonates stronger with Gucci's core competencies "
        "and appeals more effectively to the target audience, driving higher CTR and engagement."
    )
    
    return json.dumps({
        "variant_a_metrics": {
            "ctr_percentage": ctr_a,
            "engagement_rate_percentage": eng_a
        },
        "variant_b_metrics": {
            "ctr_percentage": ctr_b,
            "engagement_rate_percentage": eng_b
        },
        "winner": winner,
        "reasoning": reasoning
    })

ab_simulator_schema = {
    "type": "function",
    "function": {
        "name": "simulate_ab_test",
        "description": "Simulates an A/B test between two message variants and returns projected metrics and a reasoning for the winner. Call this when the user wants to compare two options or simulate an A/B test.",
        "parameters": {
            "type": "object",
            "properties": {
                "variant_a_description": {
                    "type": "string",
                    "description": "The text or description of variant A."
                },
                "variant_b_description": {
                    "type": "string",
                    "description": "The text or description of variant B."
                },
                "audience_segment": {
                    "type": "string",
                    "description": "The target audience segment for the test."
                }
            },
            "required": ["variant_a_description", "variant_b_description", "audience_segment"]
        }
    }
}
