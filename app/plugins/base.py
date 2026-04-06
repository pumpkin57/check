"""
插件系统基础模块

提供插件开发的核心数据结构和抽象基类。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class MetricStatus(str, Enum):
    """指标状态枚举"""
    NORMAL = "normal"
    WARNING = "warning"
    CRITICAL = "critical"


class Metric(BaseModel):
    """标准化指标数据类"""
    name: str
    value: float | int | str
    unit: str = ""
    status: MetricStatus = MetricStatus.NORMAL
    threshold: Optional[dict[str, Any]] = None
    message: str = ""


class InspectionResult(BaseModel):
    """巡检结果数据类"""
    resource_id: int
    resource_name: str
    resource_type: str
    status: MetricStatus
    metrics: list[Metric] = Field(default_factory=list)
    message: str = ""
    duration: int = 0  # 执行耗时(ms)


class InspectionPlugin(ABC):
    """巡检插件抽象基类"""

    name: str = "base_plugin"
    version: str = "1.0.0"
    resource_type: str = "base"

    @abstractmethod
    def check(self, resource: dict[str, Any], connectors: dict[str, Any]) -> InspectionResult:
        """
        执行巡检检查

        Args:
            resource: 资源信息字典
            connectors: 连接器字典，包含各种连接方式

        Returns:
            InspectionResult: 巡检结果
        """
        pass

    def get_metric_definitions(self) -> list[dict[str, Any]]:
        """
        获取插件支持的指标定义

        Returns:
            list: 指标定义列表，默认返回空列表
        """
        return []

    def validate_config(self, config: dict[str, Any]) -> bool:
        """
        验证插件配置

        Args:
            config: 插件配置字典

        Returns:
            bool: 配置是否有效，默认返回 True
        """
        return True