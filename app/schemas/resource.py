from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, Any


class ResourceBase(BaseModel):
    business_use: str = Field(..., max_length=100)  # 业务用途，必填
    display_name: Optional[str] = Field(None, max_length=100)  # 展示名称
    name: str = Field(..., max_length=100)
    type: str = Field(..., max_length=50)
    host: Optional[str] = Field(None, max_length=255)
    port: Optional[int] = None
    credentials: Optional[dict[str, Any]] = None
    tags: Optional[dict[str, Any]] = None


class ResourceCreate(ResourceBase):
    system_id: int  # 必填
    environment_id: int  # 必填
    enabled: bool = True


class ResourceUpdate(BaseModel):
    business_use: Optional[str] = Field(None, max_length=100)
    display_name: Optional[str] = Field(None, max_length=100)
    name: Optional[str] = Field(None, max_length=100)
    host: Optional[str] = Field(None, max_length=255)
    port: Optional[int] = None
    credentials: Optional[dict[str, Any]] = None
    tags: Optional[dict[str, Any]] = None
    system_id: Optional[int] = None
    environment_id: Optional[int] = None
    enabled: Optional[bool] = None


class ResourceResponse(ResourceBase):
    id: int
    system_id: Optional[int]
    system_name: Optional[str] = None
    environment_id: Optional[int]
    environment_name: Optional[str] = None
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True