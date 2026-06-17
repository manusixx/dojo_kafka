from datetime import datetime
from uuid import uuid4

from pydantic import BaseModel, Field


class NotificacionEvent(BaseModel):
    evento_id: str = Field(default_factory=lambda: str(uuid4()))
    mensaje: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)