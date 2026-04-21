from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, Any, List


class IntegrationMetricBase(BaseModel):
    """集成指标基础模型"""
    name: str = Field(..., max_length=100)
    display_name: Optional[str] = Field(None, max_length=100)
    endpoint: Optional[str] = Field(None, max_length=255)
    method: Optional[str] = Field('GET', max_length=10)
    unit: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = Field(None, max_length=500)


class IntegrationMetricCreate(IntegrationMetricBase):
    """创建集成指标"""
    enabled: bool = True


class IntegrationMetricResponse(IntegrationMetricBase):
    """集成指标响应"""
    id: int
    integration_id: int
    enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


class IntegrationBase(BaseModel):
    name: str = Field(..., max_length=100)
    type: str = Field(..., max_length=50)
    base_url: Optional[str] = Field(None, max_length=255)
    auth_type: Optional[str] = Field('none', max_length=20)
    auth_config: Optional[dict[str, Any]] = None
    headers: Optional[dict[str, Any]] = None
    timeout: Optional[int] = 30
    description: Optional[str] = Field(None, max_length=500)


class IntegrationCreate(IntegrationBase):
    enabled: bool = True
    metrics: Optional[List[IntegrationMetricCreate]] = None


class IntegrationUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    type: Optional[str] = Field(None, max_length=50)
    base_url: Optional[str] = Field(None, max_length=255)
    auth_type: Optional[str] = Field(None, max_length=20)
    auth_config: Optional[dict[str, Any]] = None
    headers: Optional[dict[str, Any]] = None
    timeout: Optional[int] = None
    description: Optional[str] = Field(None, max_length=500)
    enabled: Optional[bool] = None


class IntegrationResponse(IntegrationBase):
    id: int
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime]
    metrics: List[IntegrationMetricResponse] = []

    class Config:
        from_attributes = True


class IntegrationTestResult(BaseModel):
    success: bool
    message: str
    response_time: Optional[float] = None  # 响应时间（毫秒）


# 资源监控指标配置
class ResourceMetricConfigBase(BaseModel):
    """资源监控指标配置基础模型"""
    integration_id: int
    metric_name: str = Field(..., max_length=100)
    custom_endpoint: Optional[str] = Field(None, max_length=255)


class ResourceMetricConfigCreate(ResourceMetricConfigBase):
    """创建资源监控指标配置"""
    enabled: bool = True


class ResourceMetricConfigResponse(ResourceMetricConfigBase):
    """资源监控指标配置响应"""
    id: int
    resource_id: int
    enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True