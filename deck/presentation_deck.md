# AI Co-worker Engine: Final Presentation

## Slide 1: Title & Vision
- **Project**: AI Co-worker Engine
- **Vision**: To build a replicable engine for workplace NPCs featuring persona, memory, tool-use, and safety guardrails, enabling immersive job simulations.

## Slide 2: The Core Components
- **Persona Config (YAML)**: Dynamic prompt generation based on role and goals.
- **State & Memory**: JSON/SQLite persistence tracking task progress and "Affinity" (mood).
- **RAG & Knowledge**: FAISS index over internal documentation.
- **Tools**: Integrated Python tools (e.g., KPI Calculator).

## Slide 3: System Architecture
- **Tech Stack**: FastAPI (Backend), LangGraph (Orchestration), Gradio (UI).
- **Flow**: User Input -> Guardrails -> Supervisor Node -> NPC Node -> (RAG/Tools) -> LLM -> Output.

## Slide 4: Fast Path vs. Quality Path
- **Fast Router**: LLM classifies if a query needs facts/tools.
- **Fast Path (GPT-4o-mini)**: For casual chat, low latency, low cost.
- **Quality Path (GPT-4o + FAISS)**: For data-heavy queries, high accuracy.

## Slide 5: The Supervisor Node
- **Invisible Director**: Monitors the conversation state.
- **Stuck Detection**: If the user makes zero progress for 3 turns, the Supervisor injects a subtle, in-character hint into the NPC's prompt to nudge the user forward.

## Slide 6: Safety & Guardrails
- **Rule-Based Engine**: Regex and pattern matching before hitting the LLM.
- **Jailbreak Protection**: Detects "ignore previous instructions".
- **Off-Topic Redirection**: Blocks non-work topics (e.g., "how to build a bomb").

## Slide 7: Memory & Affinity
- **Affinity Score**: Starts at 50/100.
- **Dynamic Interaction**: Positive interactions increase affinity, resulting in warmer responses. Negative interactions (rudeness) decrease affinity, making the AI colder and less helpful.

## Slide 8: Persona Designs
- **Gucci CHRO**: Visionary, supportive, focuses on brand DNA and HR strategy.
- **Gucci CEO**: Strategic, demanding, macro-focused.
- **Regional Manager**: Practical, collaborative, detail-oriented.

## Slide 9: Edge Case Handling
- **User Looping**: Supervisor intervenes.
- **Prompt Injection**: Blocked at the API boundary, zero LLM cost incurred.
- **Missing Knowledge**: Graceful fallback to "I need to consult the documentation."

## Slide 10: Metrics & Cost Efficiency
- **Cost**: Fast Router + 4o-mini keeps baseline cost minimal.
- **Latency**: Guardrails (0ms), Fast Path (~1s), Quality Path (~3-4s).
- **Scalability**: Stateless FastAPI design allows horizontal scaling.

## Slide 11: Future Roadmap
- Voice Integration for NPCs.
- Multi-Agent conversations (e.g., CHRO and CEO in the same chat room).
- Advanced analytics dashboard for simulation grading.
