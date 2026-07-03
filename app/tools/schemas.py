from pydantic import BaseModel
from typing import List

class KPICalculatorInput(BaseModel):
    metric_name: str
    current_value: float
    target_value: float

class KPICalculatorOutput(BaseModel):
    metric_name: str
    achievement_percentage: float
    status: str

class PromptSuggestionInput(BaseModel):
    category: str
    context: str

class ABSimulatorInput(BaseModel):
    variant_a_description: str
    variant_b_description: str
    audience_segment: str

class PortfolioExportInput(BaseModel):
    trigger: bool
