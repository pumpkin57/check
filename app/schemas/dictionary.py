from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional


class DictionaryBase(BaseModel):
    name: str = Field(..., max_length=100)
    key: str = Field(..., max_length=100)
    value: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = Field(None, max_length=500)


class DictionaryCreate(DictionaryBase):
    enabled: bool = True


class DictionaryUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    key: Optional[str] = Field(None, max_length=100)
    value: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = Field(None, max_length=500)
    enabled: Optional[bool] = None


class DictionaryResponse(DictionaryBase):
    id: int
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True