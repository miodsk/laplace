from datetime import datetime
from sqlmodel import SQLModel, Field, Column
from sqlalchemy import DateTime, func, Integer
import uuid


class Document(SQLModel, table=True):
    __tablename__ = "documents"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    filename: str = Field(max_length=500)
    collection: str = Field(default="knowledge_assets", max_length=200, index=True)
    chunk_count: int = Field(default=0, sa_column=Column(Integer))
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
