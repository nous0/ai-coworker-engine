import uvicorn
import gradio as gr
from fastapi import FastAPI
from app.api.schemas import ChatRequest, ChatResponse, ConfirmRequest, ConfirmResponse
from app.orchestration.npc_agent import NPCAgent
from ui.gradio_app import demo

app = FastAPI(title="AI Coworker Engine API")
npc_agent = NPCAgent()

@app.get("/")
def read_root():
    return {"message": "Welcome to AI Coworker Engine API. UI is at /ui"}

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    result = npc_agent.respond(request.persona_id, request.message, request.session_id)
    affinity = result.state_update.persona_states[request.persona_id].affinity
    return ChatResponse(
        assistant_message=result.assistant_message,
        affinity=affinity,
        is_draft=result.is_draft,
        draft_id=result.draft_id,
        sources_used=result.sources_used
    )

@app.post("/confirm", response_model=ConfirmResponse)
def confirm_endpoint(request: ConfirmRequest):
    try:
        result = npc_agent.confirm(
            persona_id=request.persona_id,
            session_id=request.session_id,
            draft_id=request.draft_id,
            action=request.action,
            feedback=request.feedback
        )
        affinity = result.state_update.persona_states[request.persona_id].affinity
        return ConfirmResponse(
            assistant_message=result.assistant_message,
            affinity=affinity,
            status="success",
            is_draft=result.is_draft,
            draft_id=result.draft_id,
            sources_used=result.sources_used
        )
    except Exception as e:
        return ConfirmResponse(
            assistant_message=str(e),
            status="error"
        )

@app.get("/session/{session_id}")
def get_session_endpoint(session_id: str):
    state = npc_agent.memory_store.get_session(session_id)
    return state.model_dump()

@app.get("/export/{session_id}")
def export_portfolio_endpoint(session_id: str):
    state = npc_agent.memory_store.get_session(session_id)
    export_text = f"# Portfolio Export for Session {session_id}\n\n"
    
    export_text += "## Module Progress\n"
    export_text += f"Current Module: {state.current_module}\n"
    export_text += f"Completed Tasks: {', '.join(state.completed_tasks) if state.completed_tasks else 'None'}\n\n"
    
    export_text += "## Key Decisions & Deliverables\n"
    for item in state.key_decisions:
        export_text += f"- Decision: {item}\n"
    for item in state.deliverables:
        export_text += f"- Deliverable: {item}\n"
        
    return {"export": export_text}

# Mount Gradio app
app = gr.mount_gradio_app(app, demo, path="/ui")

def main():
    """Launch the FastAPI server."""
    print("launching fastapi server http://localhost:8080/docs")
    print("launching gradio server http://localhost:8080/ui")
    
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)

if __name__ == "__main__":
    main()
