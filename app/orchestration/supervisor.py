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
        state.current_hint = "The user seems stuck. Try giving them a subtle hint to move forward with the module."
        # Reset counter to avoid spamming hints every turn, or could keep it high
        state.loop_counter = 0
        
    return state
