from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from app.models.study_plan import StudyPlan

class Message(BaseModel):
    role: str # user, assistant, system, tool
    content: str

class PersonaMemory(BaseModel):
    recent_conversation: List[Message] = Field(default_factory=list)
    affinity: int = 50
    persona_summary: str = ""
    commitments: List[str] = Field(default_factory=list)

class PendingDraft(BaseModel):
    draft_id: str
    draft_content: str
    sources_used: List[str] = Field(default_factory=list)
    original_user_message: str

class SimulationState(BaseModel):
    session_id: str
    current_module: str = "module_1_introduction"
    current_task: str = "greet_user"
    completed_tasks: List[str] = Field(default_factory=list)
    key_decisions: List[str] = Field(default_factory=list)
    deliverables: List[str] = Field(default_factory=list)
    global_summary: str = ""
    persona_states: Dict[str, PersonaMemory] = Field(default_factory=dict)
    pending_draft: Optional[PendingDraft] = None
    current_study_plan: Optional[StudyPlan] = None
    
    # Supervisor state
    loop_counter: int = 0
    current_hint: Optional[str] = None
    
class RespondResult(BaseModel):
    assistant_message: str
    state_update: SimulationState
    safety_flags: List[str] = Field(default_factory=list)
    is_draft: bool = False
    draft_id: Optional[str] = None
    sources_used: Optional[List[str]] = None
