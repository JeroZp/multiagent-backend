import uuid
from sqlalchemy import Column, String, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from app.database import Base

class Log(Base):
    __tablename__ = "logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True))
    agent_name = Column(String)
    action = Column(String)
    input_snapshot = Column(JSONB)
    output_snapshot = Column(JSONB)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())