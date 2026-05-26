import uuid
from datetime import datetime

from pydantic import BaseModel


class FindingRead(BaseModel):
    id: uuid.UUID
    source_group_id: uuid.UUID
    title: str
    summary: str
    importance: int
    splash_factor: int = 5
    legitimacy_score: int = 5
    status: str
    metadata_: dict
    created_at: datetime
    updated_at: datetime
    document_ids: list[uuid.UUID] = []
    manually_watched: bool = False
    is_recent: bool = False

    model_config = {"from_attributes": True}


class FindingUpdateStatus(BaseModel):
    status: str  # new, reviewed, dismissed
