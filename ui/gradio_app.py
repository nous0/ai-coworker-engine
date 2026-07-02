import gradio as gr
import requests

def submit_message(user_message, history, session_id, persona_id):
    if not user_message:
        return gr.update(), history, gr.update(visible=False), "", ""
        
    history.append({"role": "user", "content": user_message})
    
    try:
        response = requests.post("http://127.0.0.1:8080/chat", json={
            "session_id": session_id,
            "persona_id": persona_id,
            "message": user_message
        })
        response.raise_for_status()
        data = response.json()
        
        msg = data["assistant_message"]
        affinity = data.get("affinity", 50)
        is_draft = data.get("is_draft", False)
        draft_id = data.get("draft_id", "")
        sources_used = data.get("sources_used", [])
        
        formatted_msg = f"{msg}\n\n*(System Note: Affinity: {affinity}/100)*"
        
        if is_draft:
            formatted_msg = f"**[DRAFT - Awaiting Confirmation]**\n\n{formatted_msg}"
            sources_text = "**Sources used:**\n" + "\n".join([f"- {s}" for s in sources_used]) if sources_used else "No external sources used."
            history.append({"role": "assistant", "content": formatted_msg})
            return gr.update(value="", interactive=False), history, gr.update(visible=True), sources_text, draft_id
        else:
            history.append({"role": "assistant", "content": formatted_msg})
            return gr.update(value="", interactive=True), history, gr.update(visible=False), "", ""
            
    except Exception as e:
        history.append({"role": "assistant", "content": f"Error: {e}"})
        return gr.update(value="", interactive=True), history, gr.update(visible=False), "", ""

def _replace_draft_in_history(history, new_content):
    if not history:
        return False
    # Look backwards for the last assistant draft
    for i in range(len(history)-1, -1, -1):
        msg = history[i]
        is_match = False
        
        # Dictionary format
        if isinstance(msg, dict) and msg.get("role") == "assistant":
            if "DRAFT" in str(msg.get("content", "")):
                is_match = True
        # Tuple/List format
        elif isinstance(msg, (list, tuple)) and len(msg) == 2:
            if msg[1] and "DRAFT" in str(msg[1]):
                is_match = True
        # Object format
        elif hasattr(msg, "role") and getattr(msg, "role") == "assistant":
            if "DRAFT" in str(getattr(msg, "content", "")):
                is_match = True
                
        if is_match:
            # Replace the element completely
            if isinstance(msg, (list, tuple)):
                history[i] = (msg[0], new_content)
            else:
                history[i] = {"role": "assistant", "content": new_content}
            return True
            
    return False

def handle_confirm(action, feedback, history, session_id, persona_id, draft_id):
    try:
        response = requests.post("http://127.0.0.1:8080/confirm", json={
            "session_id": session_id,
            "persona_id": persona_id,
            "draft_id": draft_id,
            "action": action,
            "feedback": feedback if feedback else None
        })
        response.raise_for_status()
        data = response.json()
        
        if data["status"] == "error":
            history.append({"role": "assistant", "content": f"Error confirming draft: {data['assistant_message']}"})
            return history, gr.update(visible=True), draft_id, gr.update(interactive=False)
            
        msg = data["assistant_message"]
        affinity = data.get("affinity", 50)
        is_draft = data.get("is_draft", False)
        new_draft_id = data.get("draft_id", "")
        sources_used = data.get("sources_used", [])
        
        formatted_msg = f"{msg}\n\n*(System Note: Affinity: {affinity}/100)*"
        
        if is_draft: # In case of reject -> regenerate draft
            formatted_msg = f"**[DRAFT - Awaiting Confirmation]**\n\n{formatted_msg}"
            sources_text = "**Sources used:**\n" + "\n".join([f"- {s}" for s in sources_used]) if sources_used else "No external sources used."
            
            if not _replace_draft_in_history(history, formatted_msg):
                history.append({"role": "assistant", "content": formatted_msg})
                
            # Keep draft group visible
            return history, gr.update(visible=True), new_draft_id, gr.update(interactive=False)
        else:
            # Approved successfully
            final_msg = f"**[Draft Approved]**\n\n{formatted_msg}"
            if not _replace_draft_in_history(history, final_msg):
                history.append({"role": "assistant", "content": final_msg})
                
            return history, gr.update(visible=False), "", gr.update(interactive=True)
            
    except Exception as e:
        history.append({"role": "assistant", "content": f"Error: {e}"})
        return history, gr.update(visible=True), draft_id, gr.update(interactive=False)

with gr.Blocks() as demo:
    gr.Markdown("# AI Co-worker Chat")
    
    with gr.Row():
        session_id = gr.Textbox(label="Session ID", value="sess_123")
        persona_id = gr.Dropdown(label="Persona ID", choices=["chro", "ceo", "regional_manager"], value="chro")
        
    chatbot = gr.Chatbot(height=500)
    
    with gr.Row():
        user_input = gr.Textbox(label="Your message", scale=4)
        send_btn = gr.Button("Send", scale=1)
        
    draft_id_state = gr.State("")
        
    with gr.Group(visible=False) as draft_group:
        gr.Markdown("### ⚠️ Draft Confirmation Required")
        draft_sources = gr.Markdown()
        draft_feedback = gr.Textbox(label="Feedback (only needed if Rejecting)", lines=2)
        with gr.Row():
            approve_btn = gr.Button("✅ Approve Draft", variant="primary")
            reject_btn = gr.Button("❌ Reject & Regenerate", variant="stop")

    # Wire up chat
    send_events = [user_input.submit, send_btn.click]
    for event in send_events:
        event(
            fn=submit_message,
            inputs=[user_input, chatbot, session_id, persona_id],
            outputs=[user_input, chatbot, draft_group, draft_sources, draft_id_state]
        )
        
    # Wire up approve
    approve_btn.click(
        fn=lambda h, s, p, d: handle_confirm("approve", "", h, s, p, d),
        inputs=[chatbot, session_id, persona_id, draft_id_state],
        outputs=[chatbot, draft_group, draft_id_state, user_input]
    )
    
    # Wire up reject
    reject_btn.click(
        fn=lambda fb, h, s, p, d: handle_confirm("reject", fb, h, s, p, d),
        inputs=[draft_feedback, chatbot, session_id, persona_id, draft_id_state],
        outputs=[chatbot, draft_group, draft_id_state, user_input]
    ).then(
        fn=lambda: "",
        inputs=None,
        outputs=[draft_feedback]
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
            persona_states = data.pop("persona_states", {})
            return data, persona_states
        except Exception as e:
            return {"error": str(e)}, {}

    refresh_btn.click(refresh_memory, inputs=[session_id], outputs=[global_mem_out, persona_mem_out])
