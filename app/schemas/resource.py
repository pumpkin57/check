from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, Any


class ResourceBase(BaseModel):
    name: str = Field(..., max_length=100)
    type: str = Field(..., max_length=50)
    host: Optional[str] = Field(None, max_length=255)
    port: Optional[int] = None
    credentials: Optional[dict[str, Any]] = None
    tags: Optional[dict[str, Any]] = None


class ResourceCreate(ResourceBase):
    system_id: Optional[int] = None
    environment_id: Optional[int] = None
    enabled: bool = True


class ResourceUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    host: Optional[str] = Field(None, max_length=255)
    port: Optional[int] = None
    credentials: Optional[dict[str, Any]] = None
    tags: Optional[dict[str, Any]] = None
    enabled: Optional[bool] = None


class ResourceResponse(ResourceBase):
    id: int
    system_id: Optional[int]
    environment_id: Optional[int]
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True