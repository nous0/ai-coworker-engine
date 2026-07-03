from app.orchestration.state import SimulationState, PersonaMemory, Message, RespondResult
from app.memory.store import MemoryStore
from app.llm.client import generate_response
from app.models.study_plan import StudyPlan
import json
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
            assistant_message=final_state.get("assistant_message") or "",
            state_update=updated_global_state,
            safety_flags=final_state.get("safety_flags", []),
            is_draft=final_state.get("is_draft", False),
            draft_id=final_state.get("draft_id"),
            sources_used=final_state.get("sources_used")
        )

    def confirm(self, persona_id: str, session_id: str, draft_id: str, action: str, feedback: str = None) -> RespondResult:
        global_state = self.memory_store.get_session(session_id)
        
        if persona_id not in global_state.persona_states:
            raise ValueError("Persona not found in session")
            
        pending_draft = global_state.pending_draft
        if not pending_draft or pending_draft.draft_id != draft_id:
            raise ValueError("Invalid or expired draft")
            
        persona_memory = global_state.persona_states[persona_id]
        
        if action == "approve":
            # Append draft to memory
            persona_memory.recent_conversation.append(Message(role="user", content=pending_draft.original_user_message))
            persona_memory.recent_conversation.append(Message(role="assistant", content=pending_draft.draft_content))
            global_state.pending_draft = None
            # Check if this draft looks like a plan, if so parse it
            if any(kw in pending_draft.original_user_message.lower() for kw in ["plan", "lộ trình", "kế hoạch", "schedule", "roadmap"]):
                schema_msg = [
                    {"role": "system", "content": "You are a JSON parser. Extract the study plan from the text into the exact JSON format matching this schema: {'title': 'string', 'sections': [{'title': 'string', 'todos': [{'id': 'unique_str', 'title': 'str', 'description': 'str', 'is_completed': false}]}]}"},
                    {"role": "user", "content": pending_draft.draft_content}
                ]
                try:
                    resp = generate_response(schema_msg, response_format={"type": "json_object"})
                    if resp.content:
                        plan_data = json.loads(resp.content)
                        global_state.current_study_plan = StudyPlan(**plan_data)
                except Exception as e:
                    print("Failed to parse study plan:", e)
                    
            self.memory_store.save_session(global_state)
            
            return RespondResult(
                assistant_message=pending_draft.draft_content,
                state_update=global_state,
                safety_flags=[],
                is_draft=False
            )
        elif action == "reject":
            # Re-invoke graph with feedback
            new_user_message = pending_draft.original_user_message
            if feedback:
                new_user_message += f"\n\n[USER FEEDBACK ON PREVIOUS DRAFT]: {feedback}"
                
            global_state.pending_draft = None # Clear old draft
            
            initial_state = {
                "user_message": new_user_message,
                "persona_id": persona_id,
                "session_id": session_id,
                "global_state": global_state,
                "assistant_message": None,
                "safety_flags": [],
                "retriever": self.retriever,
                "is_draft": False,
                "needs_draft": True # Force draft again
            }
            
            final_state = orchestrator_graph.invoke(initial_state)
            
            updated_global_state = final_state["global_state"]
            self.memory_store.save_session(updated_global_state)
            
            return RespondResult(
                assistant_message=final_state.get("assistant_message") or "",
                state_update=updated_global_state,
                safety_flags=final_state.get("safety_flags", []),
                is_draft=final_state.get("is_draft", False),
                draft_id=final_state.get("draft_id"),
                sources_used=final_state.get("sources_used")
            )
        else:
            raise ValueError("Invalid action")
