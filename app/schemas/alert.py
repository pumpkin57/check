from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, List


class AlertThresholdBase(BaseModel):
    """告警阈值基础模型"""
    min_value: float = Field(..., description="最小阈值")
    max_value: Optional[float] = Field(None, description="最大阈值，null表示无上限")
    level: str = Field(..., pattern="^(warning|critical)$", description="告警级别")
    message_template: Optional[str] = Field(None, max_length=200, description="告警消息模板")


class AlertThresholdCreate(AlertThresholdBase):
    """创建告警阈值"""
    pass


class AlertThresholdResponse(AlertThresholdBase):
    """告警阈值响应"""
    id: int
    rule_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class AlertRuleBase(BaseModel):
    """告警规则基础模型"""
    name: str = Field(..., max_length=100, description="规则名称")
    resource_type: Optional[str] = Field(None, max_length=50, description="资源类型")
    metric_name: str = Field(..., max_length=100, description="指标名称")
    operator: str = Field(..., pattern="^(>|<|>=|<=|==|!=)$", description="比较运算符")
    threshold: Optional[float] = Field(None, description="阈值（简单模式）")
    level: Optional[str] = Field(None, pattern="^(warning|critical)$", description="告警级别（简单模式）")
    enabled: bool = Field(True, description="是否启用")


class AlertRuleCreate(AlertRuleBase):
    """创建告警规则"""
    thresholds: Optional[List[AlertThresholdCreate]] = Field(None, description="多级别阈值配置")


class AlertRuleUpdate(BaseModel):
    """部分更新告警规则"""
    name: Optional[str] = Field(None, max_length=100)
    resource_type: Optional[str] = Field(None, max_length=50)
    metric_name: Optional[str] = Field(None, max_length=100)
    operator: Optional[str] = Field(None, pattern="^(>|<|>=|<=|==|!=)$")
    threshold: Optional[float] = None
    level: Optional[str] = Field(None, pattern="^(warning|critical)$")
    enabled: Optional[bool] = None
    thresholds: Optional[List[AlertThresholdCreate]] = None


class AlertRuleResponse(AlertRuleBase):
    """告警规则响应"""
    id: int
    created_at: datetime
    thresholds: List[AlertThresholdResponse] = []

    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    """告警记录响应"""
    id: int
    result_id: int
    level: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True