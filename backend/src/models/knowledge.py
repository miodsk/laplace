from datetime import datetime
from sqlmodel import SQLModel, Field, Column
from sqlalchemy import Text, DateTime, func
from sqlalchemy.dialects.postgresql import ARRAY
import uuid


class KnowledgeAsset(SQLModel, table=True):
    __tablename__ = "knowledge_assets"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    title: str = Field(max_length=500, index=True)
    content: str = Field(sa_column=Column(Text, nullable=False))
    tags: list[str] = Field(default_factory=list, sa_column=Column(ARRAY(Text)))
    collection: str = Field(default="knowledge_assets", max_length=200, index=True)
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    )
