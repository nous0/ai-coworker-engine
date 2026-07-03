from pydantic import BaseModel
from typing import Optional, List

class ChatRequest(BaseModel):
    session_id: str
    persona_id: str
    message: str

class ChatResponse(BaseModel):
    assistant_message: str
    affinity: int = 50
    is_draft: bool = False
    draft_id: Optional[str] = None
    sources_used: Optional[List[str]] = None

class ConfirmRequest(BaseModel):
    session_id: str
    persona_id: str
    draft_id: str
    action: str  # "approve" or "reject"
    feedback: Optional[str] = None

class ConfirmResponse(BaseModel):
    assistant_message: str
    affinity: int = 50
    status: str
    is_draft: bool = False
    draft_id: Optional[str] = None
    sources_used: Optional[List[str]] = None

class MarkTodoRequest(BaseModel):
    session_id: str
    todo_id: str