import yaml
from pathlib import Path
from .schemas import PersonaConfig

def load_persona(filepath: str | Path) -> PersonaConfig:
    with open(filepath, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return PersonaConfig(**data)
