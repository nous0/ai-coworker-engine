import json

def calculate_kpi(metric_name: str, current_value: float, target_value: float) -> str:
    """Calculates KPI achievement percentage."""
    if target_value == 0:
        return json.dumps({"error": "target_value cannot be zero"})
        
    percentage = (current_value / target_value) * 100
    status = "On Track" if percentage >= 100 else "Needs Improvement"
    
    return json.dumps({
        "metric_name": metric_name,
        "achievement_percentage": round(percentage, 2),
        "status": status
    })

kpi_tool_schema = {
    "type": "function",
    "function": {
        "name": "calculate_kpi",
        "description": "Calculates KPI achievement percentage.",
        "parameters": {
            "type": "object",
            "properties": {
                "metric_name": {"type": "string"},
                "current_value": {"type": "number"},
                "target_value": {"type": "number"}
            },
            "required": ["metric_name", "current_value", "target_value"]
        }
    }
}
