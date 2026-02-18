from pydantic import BaseModel
from typing import Dict, Any

class RunCreate(BaseModel):
    domain: str
    brief: Dict[str, Any]