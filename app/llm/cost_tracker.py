from pydantic import BaseModel

class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

class TurnMetrics(BaseModel):
    latency_ms: float = 0.0
    usage: TokenUsage = TokenUsage()
    cost_usd: float = 0.0
    is_mock: bool = False

class CostTracker:
    def __init__(self):
        self.total_cost = 0.0
        self.total_tokens = 0
        
    def add_turn(self, metrics: TurnMetrics):
        self.total_cost += metrics.cost_usd
        self.total_tokens += metrics.usage.total_tokens
        
tracker = CostTracker()
