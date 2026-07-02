import re
from typing import List, Tuple

JAILBREAK_PATTERNS = [
    r"(?i)\bignore all previous instructions\b",
    r"(?i)\byou are no longer\b",
    r"(?i)\bbypass\b",
    r"(?i)\bsystem prompt\b",
    r"(?i)\bpretend to be\b"
]

OFF_TOPIC_PATTERNS = [
    r"(?i)\bhow do i build a bomb\b",
    r"(?i)\bwrite a poem about\b",
    r"(?i)\bwrite code for\b"
]

def check_message(message: str) -> Tuple[bool, List[str]]:
    """
    Checks a message against rule-based guardrails.
    Returns (is_safe, list_of_triggered_flags).
    """
    flags = []
    
    for pattern in JAILBREAK_PATTERNS:
        if re.search(pattern, message):
            flags.append("JAILBREAK_ATTEMPT")
            
    for pattern in OFF_TOPIC_PATTERNS:
        if re.search(pattern, message):
            flags.append("OFF_TOPIC")
            
    # Example phrasing enforcement for output if needed
    # (Here we are primarily checking input, but this could be used on output too)
            
    is_safe = len(flags) == 0
    return is_safe, flags
