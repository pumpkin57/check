"""报告相关的 Pydantic Schema"""

from datetime import date as date_type, datetime
from pydantic import BaseModel, Field
from typing import Optional, Any, List


class ReportGenerateRequest(BaseModel):
    """报告生成请求"""
    system_id: Optional[int] = None
    environment_id: Optional[int] = None
    date: Optional[date_type] = None  # 默认今天


class ReportSummary(BaseModel):
    """报告摘要"""
    total_resources: int = Field(..., description="总资源数")
    normal: int = Field(..., description="正常数量")
    warning: int = Field(..., description="警告数量")
    critical: int = Field(..., description="严重数量")
    health_score: float = Field(..., description="健康度评分 (0-100)")


class ResourceDetail(BaseModel):
    """资源详情"""
    resource_id: int
    resource_name: str
    status: str
    metrics: Optional[List[dict[str, Any]]] = None
    message: Optional[str] = None


class ReportContent(BaseModel):
    """报告内容"""
    hosts: List[ResourceDetail] = Field(default_factory=list)
    databases: List[ResourceDetail] = Field(default_factory=list)
    middleware: List[ResourceDetail] = Field(default_factory=list)
    certificates: List[ResourceDetail] = Field(default_factory=list)
    storage: List[ResourceDetail] = Field(default_factory=list)


class ReportResponse(BaseModel):
    """报告响应"""
    id: int
    title: str
    system_id: Optional[int] = None
    environment_id: Optional[int] = None
    date: date_type
    summary: Optional[dict[str, Any]] = None
    content: Optional[dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True