import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import gradio as gr
import requests
from app.models.study_plan import get_plan_progress, mark_todo_completed, StudyPlan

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
        
        formatted_msg = msg
        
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
        
        formatted_msg = msg
        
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

def refresh_memory(sess_id, p_id):
    affinity_text = "### ❤️ Affinity: 50/100 🟡"
    try:
        resp = requests.get(f"http://127.0.0.1:8080/session/{sess_id}")
        resp.raise_for_status()
        data = resp.json()
        
        persona_states = data.get("persona_states", {})
        if p_id in persona_states:
            aff = persona_states[p_id].get("affinity", 50)
            emoji = "🟢" if aff >= 80 else "🟡" if aff >= 40 else "🔴"
            affinity_text = f"### ❤️ Affinity: {aff}/100 {emoji}"
            
        # Load progress if study plan exists
        plan_dict = data.get("current_study_plan")
        if plan_dict:
            plan = StudyPlan(**plan_dict)
            progress_md = get_plan_progress(plan)
            # Find next uncompleted todo to show for ticking
            next_todo_id = None
            next_todo_title = ""
            for s in plan.sections:
                for t in s.todos:
                    if not t.is_completed:
                        next_todo_id = t.id
                        next_todo_title = t.title
                        break
                if next_todo_id:
                    break
            
            if next_todo_id:
                tick_ui = gr.update(visible=True)
                tick_label = f"✅ Hoàn thành: {next_todo_title}"
            else:
                tick_ui = gr.update(visible=False)
                tick_label = ""
                
            return affinity_text, progress_md, tick_ui, tick_label, next_todo_id
            
        return affinity_text, "", gr.update(visible=False), "", ""
    except Exception as e:
        return affinity_text, "", gr.update(visible=False), "", ""

def load_chat_history_fn(sess_id, p_id):
    affinity_text = "### ❤️ Affinity: 50/100 🟡"
    try:
        resp = requests.get(f"http://127.0.0.1:8080/session/{sess_id}")
        resp.raise_for_status()
        data = resp.json()
        persona_states = data.get("persona_states", {})
        if p_id in persona_states:
            history = []
            recent_conv = persona_states[p_id].get("recent_conversation", [])
            for msg in recent_conv:
                history.append({"role": msg.get("role"), "content": msg.get("content")})
            
            aff = persona_states[p_id].get("affinity", 50)
            emoji = "🟢" if aff >= 80 else "🟡" if aff >= 40 else "🔴"
            affinity_text = f"### ❤️ Affinity: {aff}/100 {emoji}"
            return history, affinity_text
        return [], affinity_text
    except Exception as e:
        return [], affinity_text
        
def mark_todo_api(sess_id, todo_id):
    try:
        res = requests.post("http://127.0.0.1:8080/mark_todo", json={"session_id": sess_id, "todo_id": todo_id})
        res.raise_for_status()
        data = res.json()
        if data.get("status") == "success":
            gr.Info("Đã đánh dấu hoàn thành!")
        else:
            gr.Warning("Lỗi: " + data.get("message", "Unknown error"))
    except Exception as e:
        print(f"Error marking todo: {e}")
        gr.Warning(f"Error marking todo: {e}")

theme = gr.themes.Soft(
    primary_hue="indigo",
    secondary_hue="blue",
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "system-ui", "sans-serif"]
)

custom_css = """
.draft-alert { border-left: 4px solid #f59e0b; background-color: rgba(245, 158, 11, 0.1); border-radius: 4px; padding: 10px; margin-bottom: 10px; }
.system-note { font-size: 0.85em; color: #94a3b8; font-style: italic; }
.text-center { text-align: center; width: 100%; display: block; }
"""

js_func = """
function refresh() {
    const url = new URL(window.location);
    if (url.searchParams.get('__theme') !== 'dark') {
        url.searchParams.set('__theme', 'dark');
        window.location.href = url.href;
    }
}
"""

with gr.Blocks(theme=theme, css=custom_css, js=js_func) as demo:
    gr.Markdown("# 🤖 AI Co-worker Engine", elem_classes="system-note")
    
    with gr.Row():
        # LEFT SIDEBAR
        with gr.Column(scale=1, min_width=300):
            with gr.Group():
                gr.Markdown("### ⚙️ Session Setup")
                session_id = gr.Textbox(label="Session ID", value="sess_123")
                persona_id = gr.Dropdown(label="Persona ID", choices=["chro", "ceo", "regional_manager"], value="chro")
                affinity_display = gr.Markdown("### ❤️ Affinity: 50/100 🟡", elem_classes="text-center")
            
            with gr.Group():
                gr.Markdown("### 📚 Tiến độ học tập")
                progress_md = gr.Markdown("Loading...")
                with gr.Row(visible=False) as tick_row:
                    active_todo_id = gr.State("")
                    tick_btn = gr.Button("✅ Hoàn thành", variant="primary", size="sm")
                reset_plan_btn = gr.Button("🔄 Học lại từ đầu", variant="secondary", size="sm")
                
            export_btn = gr.Button("📦 Trích xuất báo cáo", variant="secondary")
            with gr.Accordion("Export Report", open=False, visible=False) as export_accordion:
                export_md = gr.Markdown("")
                
        # RIGHT MAIN AREA
        with gr.Column(scale=3):
            with gr.Row():
                gr.Markdown(" ", scale=1)
                clear_btn = gr.Button("🗑️ Clear Chat History", variant="stop", size="sm", scale=0, min_width=150)
            chatbot = gr.Chatbot(height=500)
            
            with gr.Group(visible=False, elem_classes="draft-alert") as draft_group:
                gr.Markdown("### ⚠️ Draft Confirmation Required")
                draft_sources = gr.Markdown()
                draft_feedback = gr.Textbox(label="Feedback (only needed if Rejecting)", lines=2)
                with gr.Row():
                    approve_btn = gr.Button("✅ Approve Draft", variant="primary")
                    reject_btn = gr.Button("❌ Reject & Regenerate", variant="stop")
            
            draft_id_state = gr.State("")
            
            with gr.Row():
                user_input = gr.Textbox(label="", placeholder="Type your message here...", scale=4, show_label=False)
                send_btn = gr.Button("Send", scale=1, variant="primary")

    # Load history on start
    session_id.change(fn=load_chat_history_fn, inputs=[session_id, persona_id], outputs=[chatbot, affinity_display])
    persona_id.change(fn=load_chat_history_fn, inputs=[session_id, persona_id], outputs=[chatbot, affinity_display])
    demo.load(fn=load_chat_history_fn, inputs=[session_id, persona_id], outputs=[chatbot, affinity_display])

    # Wire up chat
    send_events = [user_input.submit, send_btn.click]
    for event in send_events:
        event(
            fn=submit_message,
            inputs=[user_input, chatbot, session_id, persona_id],
            outputs=[user_input, chatbot, draft_group, draft_sources, draft_id_state]
        ).then(
            fn=refresh_memory,
            inputs=[session_id, persona_id],
            outputs=[affinity_display, progress_md, tick_row, tick_btn, active_todo_id]
        )
        
    # Wire up approve
    approve_btn.click(
        fn=lambda h, s, p, d: handle_confirm("approve", "", h, s, p, d),
        inputs=[chatbot, session_id, persona_id, draft_id_state],
        outputs=[chatbot, draft_group, draft_id_state, user_input]
    ).then(
        fn=refresh_memory,
        inputs=[session_id, persona_id],
        outputs=[affinity_display, progress_md, tick_row, tick_btn, active_todo_id]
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
    
    tick_btn.click(
        fn=mark_todo_api,
        inputs=[session_id, active_todo_id],
        outputs=[]
    ).then(
        fn=refresh_memory,
        inputs=[session_id, persona_id],
        outputs=[affinity_display, progress_md, tick_row, tick_btn, active_todo_id]
    )
    
    demo.load(
        fn=refresh_memory, 
        inputs=[session_id, persona_id], 
        outputs=[affinity_display, progress_md, tick_row, tick_btn, active_todo_id]
    )

    def clear_session_api_fn(sess_id):
        try:
            requests.delete(f"http://127.0.0.1:8080/session/{sess_id}")
            gr.Info("Đã xóa lịch sử chat!")
        except Exception as e:
            gr.Warning(f"Error clearing session: {e}")
        return [], "### ❤️ Affinity: 50/100 🟡"

    clear_btn.click(
        fn=clear_session_api_fn,
        inputs=[session_id],
        outputs=[chatbot, affinity_display]
    ).then(
        fn=refresh_memory,
        inputs=[session_id, persona_id],
        outputs=[affinity_display, progress_md, tick_row, tick_btn, active_todo_id]
    )

    def reset_plan_api_fn(sess_id):
        try:
            requests.post(f"http://127.0.0.1:8080/session/{sess_id}/reset_plan")
            gr.Info("Đã reset tiến độ và xóa lịch sử chat!")
        except Exception as e:
            gr.Warning(f"Error resetting plan: {e}")
        return [], "### ❤️ Affinity: 50/100 🟡"

    reset_plan_btn.click(
        fn=reset_plan_api_fn,
        inputs=[session_id],
        outputs=[chatbot, affinity_display]
    ).then(
        fn=refresh_memory,
        inputs=[session_id, persona_id],
        outputs=[affinity_display, progress_md, tick_row, tick_btn, active_todo_id]
    )

    def fetch_export(sess_id):
        try:
            res = requests.get(f"http://127.0.0.1:8080/export/{sess_id}")
            res.raise_for_status()
            return gr.update(open=True, visible=True), res.json().get("export", "No data")
        except Exception as e:
            return gr.update(open=True, visible=True), f"Error: {e}"
            
    export_btn.click(
        fn=fetch_export,
        inputs=[session_id],
        outputs=[export_accordion, export_md]
    )

if __name__ == "__main__":
    demo.launch(server_port=7860)


