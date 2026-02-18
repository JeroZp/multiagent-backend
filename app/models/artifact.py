import uuid
from sqlalchemy import Column, String, DateTime, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from app.database import Base

class Artifact(Base):
    __tablename__ = "artifacts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id"))
    artifact_type = Column(String, nullable=False)
    version = Column(Integer, default=1)
    content = Column(JSONB)
    created_by_agent = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())