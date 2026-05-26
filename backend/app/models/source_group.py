from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class SourceGroup(TimestampMixin, Base):
    __tablename__ = "source_groups"

    name: Mapped[str] = mapped_column(String(255), unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    sources = relationship("Source", back_populates="source_group", lazy="selectin")
    findings = relationship("Finding", back_populates="source_group", lazy="selectin")
    agent = relationship("Agent", back_populates="source_group", uselist=False, lazy="selectin")
