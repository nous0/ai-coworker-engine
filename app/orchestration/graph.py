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
from config.settings import settings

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
    router_prompt = f"Does the user's message EXPLICITLY ask you to create a plan, create a schedule, or summarize a topic? Reply strictly with a single letter 'Y' or 'N'.\nUser message: {state['user_message']}"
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
        
    base_prompt += f"\n\nAffinity: {persona_memory.affinity}/100."
    
    # Inject phrasing rules
    base_prompt += "\n\nCRITICAL INSTRUCTION: Use neutral phrasing. Do not use wagering language (e.g., 'I bet', 'chances are', 'probably will')."
    
    if state["global_state"].current_hint:
        base_prompt += f"\n\n[SUPERVISOR HINT]: {state['global_state'].current_hint}"
    
    messages = [{"role": "system", "content": base_prompt}]
    for msg in persona_memory.recent_conversation[-5:]:
        messages.append({"role": msg.role, "content": msg.content})
        
    messages.append({"role": "user", "content": state["user_message"]})
    
    router_prompt = f"Does the user's message require factual knowledge lookup or KPI calculations? Reply 'Y' or 'N'.\nUser message: {state['user_message']}"
    router_resp = generate_response([{"role": "user", "content": router_prompt}], model=settings.llm_model)
    needs_quality = "Y" in (router_resp.content or "").upper()
    
    assistant_message = ""
    sources = []
    
    if not needs_quality:
        final_resp = generate_response(messages, model=settings.llm_model)
        assistant_message = final_resp.content
    else:
        chunks = state["retriever"].search(state["user_message"])
        if chunks:
            context = "\n---\n".join(chunks)
            messages[0]["content"] += f"\n\nContext facts:\n{context}"
            sources.append("Internal Knowledge Base")
            
        tools = [kpi_tool_schema]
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
            final_resp = generate_response(messages, model=settings.llm_model, tools=tools)
            assistant_message = final_resp.content
        else:
            assistant_message = resp.content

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

# Build Graph
builder = StateGraph(GraphState)
builder.add_node("guardrails", guardrails_node)
builder.add_node("supervisor", supervisor_node)
builder.add_node("draft_router", draft_router_node)
builder.add_node("npc", npc_node)
builder.add_node("npc_draft", npc_draft_node)
builder.add_node("output_guardrail", output_guardrail_node)

builder.set_entry_point("guardrails")
builder.add_conditional_edges("guardrails", route_guardrails, {"end": END, "supervisor": "supervisor"})
builder.add_edge("supervisor", "draft_router")
builder.add_conditional_edges("draft_router", route_draft, {"npc_draft": "npc_draft", "npc": "npc"})
builder.add_edge("npc", "output_guardrail")
builder.add_edge("npc_draft", "output_guardrail")
builder.add_edge("output_guardrail", END)

orchestrator_graph = builder.compile()
