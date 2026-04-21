from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional


class EnvironmentBase(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = Field(None, max_length=500)


class EnvironmentCreate(EnvironmentBase):
    system_id: Optional[int] = None
    enabled: bool = True


class EnvironmentResponse(EnvironmentBase):
    id: int
    system_id: Optional[int]
    system_name: Optional[str] = None
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class SystemBase(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = Field(None, max_length=500)


class SystemCreate(SystemBase):
    enabled: bool = True


class SystemUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    enabled: Optional[bool] = None


class SystemResponse(SystemBase):
    id: int
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime]
    environments: list[EnvironmentResponse] = []

    class Config:
        from_attributes = True