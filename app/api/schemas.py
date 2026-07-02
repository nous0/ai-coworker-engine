from pydantic import BaseModel

class ChatRequest(BaseModel):
    session_id: str
    persona_id: str
    message: str

class ChatResponse(BaseModel):
    assistant_message: str
    affinity: int = 50
