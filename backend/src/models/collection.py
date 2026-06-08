from datetime import datetime
from sqlmodel import SQLModel, Field, Column
from sqlalchemy import DateTime, func


class KnowledgeCollection(SQLModel, table=True):
    __tablename__ = "knowledge_collections"

    name: str = Field(primary_key=True, max_length=200)
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
