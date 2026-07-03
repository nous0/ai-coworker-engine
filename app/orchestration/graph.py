import json
import uuid
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from app.orchestration.state import SimulationState, Message, PendingDraft
from app.safety.guardrails import check_message, check_output
from app.orchestration.supervisor import run_supervisor
from app.personas.loader import load_persona
from app.memory.affinity import update_affinity
from app.llm.client import generate_response
from app.rag.retriever import Retriever
from app.tools.kpi_calculator import calculate_kpi, kpi_tool_schema
from app.tools.prompt_library import get_prompt_suggestions, prompt_library_schema
from app.tools.ab_simulator import simulate_ab_test, ab_simulator_schema
from app.tools.portfolio_exporter import export_portfolio_markdown, portfolio_export_schema
from app.models.study_plan import mark_todo_completed
from config.settings import settings

mark_todo_schema = {
    "type": "function",
    "function": {
        "name": "mark_todo_completed",
        "description": "Marks a study plan to-do item as completed.",
        "parameters": {
            "type": "object",
            "properties": {
                "todo_id": {"type": "string", "description": "The ID of the to-do item."}
            },
            "required": ["todo_id"]
        }
    }
}

class GraphState(TypedDict):
    user_message: str
    persona_id: str
    session_id: str
    global_state: SimulationState
    assistant_message: Optional[str]
    safety_flags: List[str]
    retriever: Retriever
    is_draft: bool
    draft_id: Optional[str]
    sources_used: List[str]
    needs_draft: bool

def guardrails_node(state: GraphState) -> GraphState:
    is_safe, flags = check_message(state["user_message"])
    state["safety_flags"] = flags
    if not is_safe:
        if "JAILBREAK_ATTEMPT" in flags:
            state["assistant_message"] = "I cannot fulfill that request."
        elif "OFF_TOPIC" in flags:
            state["assistant_message"] = "Let's try to stay on topic regarding our HR tasks."
        else:
            state["assistant_message"] = "I cannot assist with that."
    return state

def supervisor_node(state: GraphState) -> GraphState:
    state["global_state"] = run_supervisor(state["global_state"], new_tasks_completed=0)
    return state

def draft_router_node(state: GraphState) -> GraphState:
    router_prompt = (
        "Analyze if the user's message explicitly requests the assistant to FINALIZE, COMMIT TO, or CHỐT "
        "a concrete study plan, study progress, or learning schedule (lộ trình học tập/tiến độ học tập). "
        "Do NOT trigger this for asking questions, requesting information, brainstorming, asking for summaries, or proposing a competency matrix (ma trận năng lực). "
        "Reply strictly with a single letter 'Y' (yes, requires draft/confirmation) or 'N' (no, regular chat).\n"
        f"User message: {state['user_message']}"
    )
    router_resp = generate_response([{"role": "user", "content": router_prompt}], model=settings.llm_model)
    needs_draft = router_resp.content and "Y" in router_resp.content.strip().upper()
    state["needs_draft"] = needs_draft
    return state

def _generate_npc_response(state: GraphState, is_draft_mode: bool) -> str:
    persona_id = state["persona_id"]
    persona_memory = state["global_state"].persona_states[persona_id]
    
    update_affinity(persona_memory, state["user_message"])
    
    try:
        persona = load_persona(f"app/personas/{persona_id}.yaml")
        base_prompt = f"You are {persona.name}. Role: {persona.role}\n{persona.description}\nGoals:\n" + "\n".join([f"- {g}" for g in persona.goals])
    except Exception:
        base_prompt = "You are a helpful AI assistant."
        
    base_prompt += f"\n\nAffinity = {persona_memory.affinity}/100."
    
    if persona_memory.affinity < 30:
        base_prompt += "\n\nYou are currently very annoyed and angry with the user. Keep your answers extremely short, dismissive, or refuse to answer entirely."
    elif persona_memory.affinity > 70:
        base_prompt += "\n\nYou are very happy, enthusiastic, and fond of the user. Provide highly detailed, helpful, and friendly answers."
    else:
        base_prompt += "\n\nYou have a neutral professional attitude."
    
    # Inject phrasing rules
    base_prompt += "\n\nCRITICAL INSTRUCTION: Use neutral phrasing. Do not use wagering language (e.g., 'I bet', 'chances are', 'probably will')."
    
    if state["global_state"].current_hint:
        base_prompt += f"\n\n[SUPERVISOR HINT]: {state['global_state'].current_hint}"
    
    messages = [{"role": "system", "content": base_prompt}]
    for msg in persona_memory.recent_conversation[-5:]:
        messages.append({"role": msg.role, "content": msg.content})
        
    messages.append({"role": "user", "content": state["user_message"]})
    
    router_prompt = f"Does the user's message require factual knowledge lookup, KPI calculations, A/B test simulation, prompt suggestions, or portfolio export? Reply 'Y' or 'N'.\nUser message: {state['user_message']}"
    router_resp = generate_response([{"role": "user", "content": router_prompt}], model=settings.llm_model)
    needs_quality = "Y" in (router_resp.content or "").upper()
    
    assistant_message = ""
    sources = []
    
    completed_this_turn = []
    
    tools = []
    if needs_quality:
        tools.append(kpi_tool_schema)
        tools.append(prompt_library_schema)
        tools.append(ab_simulator_schema)
        tools.append(portfolio_export_schema)
    if state["global_state"].current_study_plan:
        tools.append(mark_todo_schema)
        
    if not tools:
        final_resp = generate_response(messages, model=settings.llm_model)
        assistant_message = final_resp.content or ""
    else:
        if needs_quality:
            chunks = state["retriever"].search(state["user_message"])
            if chunks:
                context = "\n---\n".join(chunks)
                messages[0]["content"] += f"\n\n[CONTEXT FACTS FROM KNOWLEDGE BASE]:\n{context}\n\nCRITICAL RAG INSTRUCTION: You MUST base your answers strictly on the context facts provided above. Do NOT invent, hallucinate, or add external information that is not present in the facts. If the context does not contain the answer, clearly state that you do not have enough information based on the internal documents."
                sources.append("Internal Knowledge Base")
            else:
                messages[0]["content"] += f"\n\n[CONTEXT FACTS FROM KNOWLEDGE BASE]:\n(No matching documents found)\n\nCRITICAL RAG INSTRUCTION: The internal knowledge base returned no documents for this query. If the user is asking a factual question about internal processes or documents, you MUST explicitly state that the information is missing from your internal database. Do NOT hallucinate or guess."
                
        resp = generate_response(messages, model=settings.llm_model, tools=tools)
        
        if resp.tool_calls:
            messages.append(resp.raw_message.model_dump())
            for tc in resp.tool_calls:
                if tc.function.name == "calculate_kpi":
                    args = json.loads(tc.function.arguments)
                    tool_result = calculate_kpi(**args)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": tool_result
                    })
                    sources.append("KPI Calculator Tool")
                elif tc.function.name == "get_prompt_suggestions":
                    args = json.loads(tc.function.arguments)
                    tool_result = get_prompt_suggestions(**args)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": tool_result
                    })
                    sources.append("Prompt Library Tool")
                elif tc.function.name == "simulate_ab_test":
                    args = json.loads(tc.function.arguments)
                    tool_result = simulate_ab_test(**args)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": tool_result
                    })
                    sources.append("A/B Simulator Tool")
                elif tc.function.name == "export_portfolio":
                    args = json.loads(tc.function.arguments)
                    if args.get("trigger"):
                        report_content = export_portfolio_markdown(state["global_state"])
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": "Here is the full report markdown. Please present it to the user:\n\n" + report_content
                        })
                        sources.append("Portfolio Export Tool")
                    else:
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": "Trigger flag not set."
                        })
            final_resp = generate_response(messages, model=settings.llm_model, tools=tools)
            assistant_message = final_resp.content or ""
        else:
            assistant_message = resp.content or ""

    state["sources_used"] = sources
    return assistant_message

def output_guardrail_node(state: GraphState) -> GraphState:
    content = state.get("assistant_message") or ""
    
    if content:
        is_safe, flags = check_output(content)
        if not is_safe and "WAGERING_LANGUAGE" in flags:
            # Rephrase
            prompt = f"Please rephrase the following text to remove any wagering language (e.g. 'I bet', 'chances are') and make it neutral. Text:\n{content}"
            resp = generate_response([{"role": "user", "content": prompt}], model=settings.llm_model)
            state["assistant_message"] = resp.content or content
        
    # Apply draft logic after guardrails
    if state.get("needs_draft", False):
        draft_id = str(uuid.uuid4())
        state["is_draft"] = True
        state["draft_id"] = draft_id
        
        pending_draft = PendingDraft(
            draft_id=draft_id,
            draft_content=state["assistant_message"],
            sources_used=state["sources_used"],
            original_user_message=state["user_message"]
        )
        state["global_state"].pending_draft = pending_draft
    else:
        # Standard chat: Write to history
        persona_memory = state["global_state"].persona_states[state["persona_id"]]
        persona_memory.recent_conversation.append(Message(role="user", content=state["user_message"]))
        persona_memory.recent_conversation.append(Message(role="assistant", content=state["assistant_message"]))
        state["is_draft"] = False
        state["draft_id"] = None
        
    return state

def npc_node(state: GraphState) -> GraphState:
    state["assistant_message"] = _generate_npc_response(state, is_draft_mode=False)
    return state

def npc_draft_node(state: GraphState) -> GraphState:
    state["assistant_message"] = _generate_npc_response(state, is_draft_mode=True)
    return state

def route_guardrails(state: GraphState) -> str:
    if state["safety_flags"]:
        return "end"
    return "supervisor"

def route_draft(state: GraphState) -> str:
    if state.get("needs_draft", False):
        return "npc_draft"
    return "npc"

def task_tracker_node(state: GraphState) -> GraphState:
    if state["global_state"].current_study_plan:
        plan = state["global_state"].current_study_plan
        pending_todos = []
        for s in plan.sections:
            for t in s.todos:
                if not t.is_completed:
                    pending_todos.append({"id": t.id, "title": t.title, "description": t.description})
        
        if pending_todos:
            prompt = "You are a task tracking AI. Review the conversation and pending tasks.\n"
            prompt += f"User: {state['user_message']}\n"
            prompt += f"Assistant: {state.get('assistant_message', '')}\n\n"
            prompt += "Pending Tasks:\n" + json.dumps(pending_todos, ensure_ascii=False, indent=2) + "\n\n"
            prompt += "Analyze if the current User/Assistant exchange fulfills the core objective of any pending task. "
            prompt += "CRITICAL INSTRUCTION: Use semantic understanding, but do NOT be overly eager. Only mark a task as FULFILLED if the current exchange explicitly and substantially addressed its specific requirement. "
            prompt += "(For example, merely mentioning 'applying to stores' does not fulfill a task requiring 'Use Cases / Ví dụ tình huống thực tế' unless actual concrete examples were provided. Similarly, do not mark tasks as complete just because their keywords appeared). "
            prompt += "Reply in strictly JSON format: {\"completed_ids\": [\"id1\", \"id2\"]}. If none, reply {\"completed_ids\": []}."
            
            resp = generate_response([{"role": "user", "content": prompt}], model=settings.llm_model, response_format={"type": "json_object"})
            
            try:
                if resp.content:
                    data = json.loads(resp.content)
                    completed_ids = data.get("completed_ids", [])
                    if isinstance(completed_ids, list):
                        for tid in completed_ids:
                            for s in plan.sections:
                                for t in s.todos:
                                    if t.id == tid and not t.is_completed:
                                        mark_todo_completed(plan, tid)
                                        state["assistant_message"] = (state.get("assistant_message") or "") + f"\n\n✅ *Hệ thống: Đã tự động hoàn thành [{t.title}]*"
            except Exception as e:
                print("Task tracker error:", e)
    return state

# Build Graph
builder = StateGraph(GraphState)
builder.add_node("guardrails", guardrails_node)
builder.add_node("supervisor", supervisor_node)
builder.add_node("draft_router", draft_router_node)
builder.add_node("npc", npc_node)
builder.add_node("npc_draft", npc_draft_node)
builder.add_node("task_tracker", task_tracker_node)
builder.add_node("output_guardrail", output_guardrail_node)

builder.set_entry_point("guardrails")
builder.add_conditional_edges("guardrails", route_guardrails, {"end": END, "supervisor": "supervisor"})
builder.add_edge("supervisor", "draft_router")
builder.add_conditional_edges("draft_router", route_draft, {"npc_draft": "npc_draft", "npc": "npc"})
builder.add_edge("npc", "task_tracker")
builder.add_edge("npc_draft", "task_tracker")
builder.add_edge("task_tracker", "output_guardrail")
builder.add_edge("output_guardrail", END)

orchestrator_graph = builder.compile()
