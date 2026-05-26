import uuid
from datetime import datetime

from pydantic import BaseModel


class RawItemRead(BaseModel):
    id: uuid.UUID
    source_id: uuid.UUID
    external_id: str
    source_type: str
    payload: dict
    fetched_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}
