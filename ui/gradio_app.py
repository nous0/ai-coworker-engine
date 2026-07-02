import gradio as gr
import requests

def chat_fn(message, history, session_id, persona_id):
    try:
        response = requests.post("http://127.0.0.1:8080/chat", json={
            "session_id": session_id,
            "persona_id": persona_id,
            "message": message
        })
        response.raise_for_status()
        data = response.json()
        msg = data["assistant_message"]
        affinity = data.get("affinity", 50)
        return f"{msg}\n\n*(System Note: Affinity: {affinity}/100)*"
    except Exception as e:
        return f"Error: {e}"

with gr.Blocks() as demo:
    gr.Markdown("# AI Co-worker Chat")
    
    with gr.Row():
        session_id = gr.Textbox(label="Session ID", value="sess_123")
        persona_id = gr.Dropdown(label="Persona ID", choices=["chro", "ceo", "regional_manager"], value="chro")
        
    chatbot = gr.ChatInterface(
        fn=chat_fn,
        additional_inputs=[session_id, persona_id],
    )
    
    with gr.Accordion("Debug Memory View", open=False):
        refresh_btn = gr.Button("Refresh Memory State")
        global_mem_out = gr.JSON(label="Simulation State (Metadata)")
        persona_mem_out = gr.JSON(label="Persona States (Memory & Affinity)")

    def refresh_memory(sess_id):
        try:
            resp = requests.get(f"http://127.0.0.1:8080/session/{sess_id}")
            resp.raise_for_status()
            data = resp.json()
            
            # Extract persona states
            persona_states = data.pop("persona_states", {})
            # What's left is the pure simulation metadata
            simulation_state = data
            
            return simulation_state, persona_states
        except Exception as e:
            return {"error": str(e)}, {}

    refresh_btn.click(refresh_memory, inputs=[session_id], outputs=[global_mem_out, persona_mem_out])
