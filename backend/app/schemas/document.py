import uuid
from datetime import datetime

from pydantic import BaseModel


class DocumentRead(BaseModel):
    id: uuid.UUID
    raw_item_id: uuid.UUID | None
    source_id: uuid.UUID
    document_type: str
    title: str | None
    content: str
    author: str | None
    url: str | None
    published_at: datetime | None
    metadata_: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
