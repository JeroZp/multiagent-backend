from pydantic import BaseModel
from typing import Dict, Any, Optional

class ArtifactCallback(BaseModel):
    artifact: Optional[Dict[str, Any]] = None
    artifact_type: Optional[str] = None
    changes_made: Optional[Any] = None
    justification: Optional[Any] = None