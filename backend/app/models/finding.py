import uuid

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Table, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

finding_documents = Table(
    "finding_documents",
    Base.metadata,
    Column("finding_id", UUID(as_uuid=True), ForeignKey("findings.id"), primary_key=True),
    Column("document_id", UUID(as_uuid=True), ForeignKey("documents.id"), primary_key=True),
)


class Finding(TimestampMixin, Base):
    __tablename__ = "findings"

    source_group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("source_groups.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(500))
    summary: Mapped[str] = mapped_column(Text)
    importance: Mapped[int] = mapped_column(Integer, default=5)  # 1-10
    status: Mapped[str] = mapped_column(String(50), default="new")  # new, reviewed, dismissed
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    manually_watched: Mapped[bool] = mapped_column(Boolean, default=False)
    is_recent: Mapped[bool] = mapped_column(Boolean, default=False)

    source_group = relationship("SourceGroup", back_populates="findings")
    documents = relationship(
        "Document", secondary=finding_documents, back_populates="findings",
        lazy="selectin",
    )
