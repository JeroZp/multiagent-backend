from pydantic import BaseModel
from typing import Any, Dict


class FeedbackRequest(BaseModel):
    artifact_type: str
    feedback: Dict[str, Any]