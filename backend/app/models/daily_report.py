from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class DailyReport(TimestampMixin, Base):
    __tablename__ = "daily_reports"

    title: Mapped[str] = mapped_column(String(255))
    pdf_filename: Mapped[str] = mapped_column(String(255))
    pdf_path: Mapped[str] = mapped_column(String(2000))
    source_group_ids: Mapped[list[str]] = mapped_column(JSONB, default=list)
    query: Mapped[str | None] = mapped_column(Text, nullable=True)
    sync_first: Mapped[bool] = mapped_column(Boolean, default=True)
    ignore_history: Mapped[bool] = mapped_column(Boolean, default=False)
    documents_analyzed: Mapped[int] = mapped_column(Integer, default=0)
    findings_created: Mapped[int] = mapped_column(Integer, default=0)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
