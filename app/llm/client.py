import time
import json
from typing import Optional, Any, List, Dict
from pydantic import BaseModel
from config.settings import settings
from .cost_tracker import TurnMetrics, TokenUsage, tracker

try:
    from openai import OpenAI
    client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None
except ImportError:
    client = None

class LLMResponse(BaseModel):
    content: Optional[str] = None
    tool_calls: Optional[List[Any]] = None
    metrics: TurnMetrics
    raw_message: Optional[Any] = None

def generate_response(
    messages: List[Dict[str, Any]], 
    model: str = settings.llm_model, 
    tools: Optional[List[Dict[str, Any]]] = None,
    mock_fallback: bool = True,
    temperature: float = 0.2,
    **extra_kwargs
) -> LLMResponse:
    start_time = time.time()
    
    if client is None or not settings.openai_api_key:
        if mock_fallback:
            latency = (time.time() - start_time) * 1000
            metrics = TurnMetrics(
                latency_ms=latency,
                usage=TokenUsage(prompt_tokens=10, completion_tokens=20, total_tokens=30),
                cost_usd=0.0001,
                is_mock=True
            )
            tracker.add_turn(metrics)
            return LLMResponse(
                content="[Mock] This is a mock response because no API key is provided.",
                metrics=metrics
            )
        else:
            raise ValueError("OpenAI client not configured")

    kwargs = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        **extra_kwargs
    }
    if tools:
        kwargs["tools"] = tools

    response = client.chat.completions.create(**kwargs)
    
    latency = (time.time() - start_time) * 1000
    usage = response.usage
    
    # Cost approximation
    if "mini" in model:
        cost = (usage.prompt_tokens * 0.150 + usage.completion_tokens * 0.600) / 1000000
    else:
        cost = (usage.prompt_tokens * 5.0 + usage.completion_tokens * 15.0) / 1000000
        
    metrics = TurnMetrics(
        latency_ms=latency,
        usage=TokenUsage(
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens
        ),
        cost_usd=cost,
        is_mock=False
    )
    tracker.add_turn(metrics)
    
    message = response.choices[0].message
    
    return LLMResponse(
        content=message.content,
        tool_calls=message.tool_calls,
        metrics=metrics,
        raw_message=message
    )
