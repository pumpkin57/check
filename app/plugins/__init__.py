"""
插件系统

提供资源巡检插件的标准接口和数据结构。
"""

from app.plugins.base import (
    MetricStatus,
    Metric,
    InspectionResult,
    InspectionPlugin,
)
from app.plugins.manager import PluginManager, get_plugin_manager

__all__ = [
    "MetricStatus",
    "Metric",
    "InspectionResult",
    "InspectionPlugin",
    "PluginManager",
    "get_plugin_manager",
]