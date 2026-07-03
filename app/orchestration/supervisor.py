from app.orchestration.state import SimulationState

def run_supervisor(state: SimulationState, new_tasks_completed: int) -> SimulationState:
    """
    Supervisor node logic:
    - Tracks module progress.
    - Detects if the user is stuck (no progress over multiple turns).
    - Injects a subtle in-character hint if stuck.
    """
    if new_tasks_completed == 0:
        state.loop_counter += 1
    else:
        state.loop_counter = 0
        state.current_hint = None
        
    if state.loop_counter >= 3:
        # Stuck detected
        module_1_done = False
        if state.current_study_plan and state.current_study_plan.sections:
            module_1_done = all(t.is_completed for t in state.current_study_plan.sections[0].todos)
            
        if not module_1_done:
            state.current_hint = (
                "The user seems stuck or unfocused. Gently redirect them to explore the Competency Framework "
                "(Vision, Entrepreneurship, Passion, Trust) or ask them to propose a first-draft competency matrix "
                "with 4 themes and 3 levels."
            )
        else:
            state.current_hint = "The user seems stuck. Try giving them a subtle hint to move forward with the next module."
            
        # Reset counter to avoid spamming hints every turn, or could keep it high
        state.loop_counter = 0
        
    return state
