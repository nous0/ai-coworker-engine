import json
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from app.orchestration.state import SimulationState, Message
from app.safety.guardrails import check_message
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
    # Here we mock new_tasks_completed for demonstration, normally this would come from tool or state diff
    # We will assume 0 tasks completed this turn unless we hook it up to a specific evaluation.
    state["global_state"] = run_supervisor(state["global_state"], new_tasks_completed=0)
    return state

def npc_node(state: GraphState) -> GraphState:
    # Load memory and persona
    persona_id = state["persona_id"]
    persona_memory = state["global_state"].persona_states[persona_id]
    
    update_affinity(persona_memory, state["user_message"])
    
    try:
        persona = load_persona(f"app/personas/{persona_id}.yaml")
        base_prompt = f"You are {persona.name}. Role: {persona.role}\n{persona.description}\nGoals:\n" + "\n".join([f"- {g}" for g in persona.goals])
    except Exception:
        base_prompt = "You are a helpful AI assistant."
        
    base_prompt += f"\n\nAffinity: {persona_memory.affinity}/100."
    
    # Inject Hint if present
    if state["global_state"].current_hint:
        base_prompt += f"\n\n[SUPERVISOR HINT]: {state['global_state'].current_hint}"
    
    # Build chat history
    messages = [{"role": "system", "content": base_prompt}]
    for msg in persona_memory.recent_conversation[-5:]:
        messages.append({"role": msg.role, "content": msg.content})
        
    messages.append({"role": "user", "content": state["user_message"]})
    
    # FAST ROUTER
    router_prompt = f"Does the user's message require factual knowledge lookup or KPI calculations? Reply 'Y' or 'N'.\nUser message: {state['user_message']}"
    router_resp = generate_response([{"role": "user", "content": router_prompt}], model=settings.llm_model)
    needs_quality = "Y" in (router_resp.content or "").upper()
    
    if not needs_quality:
        final_resp = generate_response(messages, model=settings.llm_model)
        state["assistant_message"] = final_resp.content
    else:
        # QUALITY PATH (RAG + TOOLS)
        chunks = state["retriever"].search(state["user_message"])
        if chunks:
            context = "\n---\n".join(chunks)
            messages[0]["content"] += f"\n\nContext facts:\n{context}"
            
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
            final_resp = generate_response(messages, model=settings.llm_model, tools=tools)
            state["assistant_message"] = final_resp.content
        else:
            state["assistant_message"] = resp.content

    # Update history
    persona_memory.recent_conversation.append(Message(role="user", content=state["user_message"]))
    persona_memory.recent_conversation.append(Message(role="assistant", content=state["assistant_message"]))

    return state

def route_guardrails(state: GraphState) -> str:
    if state["safety_flags"]:
        return "end"
    return "supervisor"

# Build Graph
builder = StateGraph(GraphState)
builder.add_node("guardrails", guardrails_node)
builder.add_node("supervisor", supervisor_node)
builder.add_node("npc", npc_node)

builder.set_entry_point("guardrails")
builder.add_conditional_edges("guardrails", route_guardrails, {"end": END, "supervisor": "supervisor"})
builder.add_edge("supervisor", "npc")
builder.add_edge("npc", END)

orchestrator_graph = builder.compile()
