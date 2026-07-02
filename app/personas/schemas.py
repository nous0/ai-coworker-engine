from pydantic import BaseModel, Field
from typing import List, Optional

class PersonaConfig(BaseModel):
    id: str
    role: str
    name: str
    description: str
    goals: List[str] = Field(default_factory=list)
    hidden_constraints: List[str] = Field(default_factory=list)
    refusal_rules: List[str] = Field(default_factory=list)
