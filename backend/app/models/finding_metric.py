import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class FindingMetric(Base):
    __tablename__ = "finding_metrics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    finding_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("findings.id"), nullable=False, index=True
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    wes: Mapped[float] = mapped_column(default=0.0)  # weighted engagement score
    reach: Mapped[int] = mapped_column(default=0)  # total impressions
    breakdown: Mapped[dict] = mapped_column(JSONB, default=dict)
    doc_count: Mapped[int] = mapped_column(default=0)

    finding = relationship("Finding")
