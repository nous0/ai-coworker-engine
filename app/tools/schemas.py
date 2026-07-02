from pydantic import BaseModel

class KPICalculatorInput(BaseModel):
    metric_name: str
    current_value: float
    target_value: float

class KPICalculatorOutput(BaseModel):
    metric_name: str
    achievement_percentage: float
    status: str
