from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, Any, List


class InspectionTaskBase(BaseModel):
    name: str = Field(..., max_length=100)
    inspection_type: str = Field(..., max_length=50)
    schedule: Optional[str] = Field(None, max_length=100)


class InspectionTaskCreate(InspectionTaskBase):
    resource_id: int
    enabled: bool = True


class InspectionTaskResponse(InspectionTaskBase):
    id: int
    resource_id: int
    enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


class InspectionResultResponse(BaseModel):
    id: int
    task_id: int
    resource_id: int
    status: str
    metrics: Optional[List[dict[str, Any]]]
    message: Optional[str]
    executed_at: datetime
    duration: Optional[int]

    class Config:
        from_attributes = True