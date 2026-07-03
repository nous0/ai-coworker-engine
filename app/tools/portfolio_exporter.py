import json
from app.orchestration.state import SimulationState
from app.models.study_plan import get_plan_progress

def export_portfolio_markdown(state: SimulationState) -> str:
    """Generates a complete portfolio export in Markdown format from the state."""
    md = f"# Portfolio Export - Session {state.session_id}\n\n"
    
    # Study Plan Progress
    if state.current_study_plan:
        md += "## Study Plan Progress\n\n"
        md += get_plan_progress(state.current_study_plan)
        md += "\n\n"
        
    md += "## Key Decisions & Deliverables\n\n"
    if not state.key_decisions and not state.deliverables:
        md += "*No decisions or deliverables recorded yet.*\n\n"
    else:
        for decision in state.key_decisions:
            md += f"- **Decision**: {decision}\n"
        for deliverable in state.deliverables:
            md += f"- **Deliverable**: {deliverable}\n"
        md += "\n"
        
    md += "## Conversation Summary\n\n"
    for persona_id, memory in state.persona_states.items():
        if memory.recent_conversation:
            md += f"### Chat with {persona_id.upper()}\n"
            md += f"- **Affinity**: {memory.affinity}/100\n"
            # Summarize the last few turns
            for msg in memory.recent_conversation[-4:]:
                role = "User" if msg.role == "user" else "Co-worker"
                snippet = msg.content[:100] + ("..." if len(msg.content) > 100 else "")
                snippet = snippet.replace("\n", " ")
                md += f"- **{role}**: {snippet}\n"
            md += "\n"
            
    return md

portfolio_export_schema = {
    "type": "function",
    "function": {
        "name": "export_portfolio",
        "description": "Exports the entire session portfolio (plan, posts, exec update) to a Markdown document. Call this when the user explicitly asks to export the portfolio, create a report, or summarize the entire session deliverables.",
        "parameters": {
            "type": "object",
            "properties": {
                "trigger": {
                    "type": "boolean",
                    "description": "Set to true to trigger the export."
                }
            },
            "required": ["trigger"]
        }
    }
}
