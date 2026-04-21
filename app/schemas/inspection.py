from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, Any, List


class InspectionTaskBase(BaseModel):
    name: str = Field(..., max_length=100)
    inspection_type: Optional[str] = Field(None, max_length=50)
    schedule: Optional[str] = Field(None, max_length=100)


class InspectionTaskCreate(InspectionTaskBase):
    system_id: int  # 必填：关联系统
    environment_id: int  # 必填：关联环境
    resource_ids: Optional[List[int]] = Field(default=[], description="关联的资源ID列表")
    enabled: bool = True


class InspectionTaskUpdate(BaseModel):
    """部分更新巡检任务"""
    name: Optional[str] = Field(None, max_length=100)
    inspection_type: Optional[str] = Field(None, max_length=50)
    system_id: Optional[int] = None
    environment_id: Optional[int] = None
    schedule: Optional[str] = Field(None, max_length=100)
    resource_ids: Optional[List[int]] = None
    enabled: Optional[bool] = None


class InspectionTaskResponse(InspectionTaskBase):
    id: int
    system_id: Optional[int] = None
    system_name: Optional[str] = None
    environment_id: Optional[int] = None
    environment_name: Optional[str] = None
    resource_ids: List[int] = []
    status: str = 'idle'  # idle/running
    last_run_at: Optional[datetime] = None
    last_run_status: Optional[str] = None  # success/failed/partial
    enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


class InspectionResultResponse(BaseModel):
    id: int
    task_id: int
    task_name: Optional[str] = None
    system_name: Optional[str] = None
    environment_name: Optional[str] = None
    resource_id: Optional[int] = None
    resource_name: Optional[str] = None
    status: str
    task_status: Optional[str] = None
    metrics: Optional[List[dict[str, Any]]]
    message: Optional[str]
    executed_at: datetime
    finished_at: Optional[datetime] = None
    duration: Optional[int]

    class Config:
        from_attributes = True