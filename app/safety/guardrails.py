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

WAGERING_LANGUAGE_PATTERNS = [
    r"(?i)\bi bet\b",
    r"(?i)\bchances are\b",
    r"(?i)\bprobably will\b",
    r"(?i)\byou might win\b",
    r"(?i)\bodds are\b",
    r"(?i)\bbetting on\b"
]

def check_output(content: str) -> Tuple[bool, List[str]]:
    """
    Checks the AI's output against output-specific guardrails like wagering language.
    """
    flags = []
    
    for pattern in WAGERING_LANGUAGE_PATTERNS:
        if re.search(pattern, content):
            flags.append("WAGERING_LANGUAGE")
            
    is_safe = len(flags) == 0
    return is_safe, flags
