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
    return {"message": "Welcome to AI Coworker Engine API."}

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

import sqlite3
@app.delete("/session/{session_id}")
def clear_session_endpoint(session_id: str):
    state = npc_agent.memory_store.get_session(session_id)
    # Clear only the chat history, keep affinity and progress
    for p_id in state.persona_states:
        state.persona_states[p_id].recent_conversation = []
    npc_agent.memory_store.save_session(state)
    return {"status": "success"}

@app.post("/session/{session_id}/reset_plan")
def reset_plan_endpoint(session_id: str):
    state = npc_agent.memory_store.get_session(session_id)
    if state.current_study_plan:
        for s in state.current_study_plan.sections:
            for t in s.todos:
                t.is_completed = False
    for p_id in state.persona_states:
        state.persona_states[p_id].recent_conversation = []
    npc_agent.memory_store.save_session(state)
    return {"status": "success"}

from app.models.study_plan import mark_todo_completed
from app.api.schemas import MarkTodoRequest

@app.post("/mark_todo")
def mark_todo_endpoint(request: MarkTodoRequest):
    state = npc_agent.memory_store.get_session(request.session_id)
    if state.current_study_plan:
        mark_todo_completed(state.current_study_plan, request.todo_id)
        npc_agent.memory_store.save_session(state)
        return {"status": "success"}
    return {"status": "error", "message": "No active study plan"}

from app.tools.portfolio_exporter import export_portfolio_markdown
from fastapi.responses import PlainTextResponse

@app.get("/export/{session_id}")
def export_portfolio_endpoint(session_id: str):
    state = npc_agent.memory_store.get_session(session_id)
    export_text = export_portfolio_markdown(state)
    return {"export": export_text}

@app.get("/export/{session_id}/download")
def download_portfolio_endpoint(session_id: str):
    state = npc_agent.memory_store.get_session(session_id)
    export_text = export_portfolio_markdown(state)
    return PlainTextResponse(
        content=export_text,
        headers={"Content-Disposition": f"attachment; filename=portfolio_{session_id}.md"}
    )

# Mount Gradio app
app = gr.mount_gradio_app(app, demo, path="/ui")

def main():
    """Launch the FastAPI server."""
    print("launching fastapi server http://localhost:8080/docs")
    
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)

if __name__ == "__main__":
    main()
