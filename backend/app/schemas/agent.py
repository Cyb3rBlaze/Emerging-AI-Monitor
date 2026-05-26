import uuid
from datetime import datetime

from pydantic import BaseModel


class AgentRead(BaseModel):
    id: uuid.UUID
    source_group_id: uuid.UUID
    name: str
    status: str
    last_run_at: datetime | None
    config: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
