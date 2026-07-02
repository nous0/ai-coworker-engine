from app.orchestration.state import SimulationState, PersonaMemory, Message, RespondResult
from app.memory.store import MemoryStore
from app.rag.retriever import Retriever
from app.orchestration.graph import orchestrator_graph

class NPCAgent:
    def __init__(self):
        self.memory_store = MemoryStore()
        self.retriever = Retriever()

    def respond(self, persona_id: str, user_message: str, session_id: str) -> RespondResult:
        global_state = self.memory_store.get_session(session_id)
        
        if persona_id not in global_state.persona_states:
            global_state.persona_states[persona_id] = PersonaMemory()
            
        initial_state = {
            "user_message": user_message,
            "persona_id": persona_id,
            "session_id": session_id,
            "global_state": global_state,
            "assistant_message": None,
            "safety_flags": [],
            "retriever": self.retriever
        }
        
        final_state = orchestrator_graph.invoke(initial_state)
        
        # Save updated state
        updated_global_state = final_state["global_state"]
        self.memory_store.save_session(updated_global_state)
        
        return RespondResult(
            assistant_message=final_state["assistant_message"] or "",
            state_update=updated_global_state,
            safety_flags=final_state["safety_flags"]
        )
