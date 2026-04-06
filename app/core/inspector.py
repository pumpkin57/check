"""
巡检引擎模块

负责协调任务执行、选择插件、管理连接器。
"""

import time
import logging
from typing import Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.plugins.manager import get_plugin_manager
from app.plugins.base import InspectionResult, MetricStatus
from app.connectors.ssh_connector import SSHConnector

logger = logging.getLogger(__name__)


class Inspector:
    """巡检引擎"""

    def __init__(self, max_workers: int = 10):
        self.plugin_manager = get_plugin_manager()
        self.max_workers = max_workers

    def inspect_resource(self, resource, plugin_name: str = None) -> InspectionResult:
        """
        巡检单个资源

        Args:
            resource: 资源对象，需包含 id, name, type, host, port, credentials, tags 属性
            plugin_name: 可选的插件名称，若不指定则根据资源类型自动选择

        Returns:
            InspectionResult: 巡检结果
        """
        start_time = time.time()

        # 获取插件
        if plugin_name:
            plugin = self.plugin_manager.get_plugin(plugin_name)
        else:
            plugins = self.plugin_manager.get_plugins_by_type(resource.type)
            plugin = plugins[0] if plugins else None

        if not plugin:
            return InspectionResult(
                resource_id=resource.id,
                resource_name=resource.name,
                resource_type=resource.type,
                status=MetricStatus.CRITICAL,
                metrics=[],
                message=f"未找到适用于资源类型 '{resource.type}' 的插件"
            )

        # 准备连接器
        connectors = self._create_connectors(resource)

        try:
            result = plugin.check(
                resource={
                    "id": resource.id,
                    "name": resource.name,
                    "type": resource.type,
                    "host": resource.host,
                    "port": resource.port,
                    "credentials": resource.credentials or {},
                    "tags": resource.tags or {}
                },
                connectors=connectors
            )
            result.duration = int((time.time() - start_time) * 1000)
            return result
        except Exception as e:
            logger.error(f"巡检资源 {resource.name} 失败: {e}")
            return InspectionResult(
                resource_id=resource.id,
                resource_name=resource.name,
                resource_type=resource.type,
                status=MetricStatus.CRITICAL,
                metrics=[],
                message=f"巡检执行异常: {str(e)}",
                duration=int((time.time() - start_time) * 1000)
            )
        finally:
            self._close_connectors(connectors)

    def inspect_resources(self, resources: list) -> list[InspectionResult]:
        """
        并发巡检多个资源

        Args:
            resources: 资源对象列表

        Returns:
            list[InspectionResult]: 巡检结果列表
        """
        results = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_resource = {
                executor.submit(self.inspect_resource, r): r
                for r in resources
            }
            for future in as_completed(future_to_resource):
                resource = future_to_resource[future]
                try:
                    results.append(future.result())
                except Exception as e:
                    logger.error(f"巡检资源 {resource.name} 异常: {e}")
                    results.append(InspectionResult(
                        resource_id=resource.id,
                        resource_name=resource.name,
                        resource_type=resource.type,
                        status=MetricStatus.CRITICAL,
                        metrics=[],
                        message=f"巡检异常: {str(e)}"
                    ))
        return results

    def _create_connectors(self, resource) -> dict:
        """
        根据资源类型创建连接器

        Args:
            resource: 资源对象

        Returns:
            dict: 连接器字典，键为连接器名称，值为连接器实例
        """
        connectors = {}
        if resource.type in ("host", "middleware"):
            connectors["ssh"] = SSHConnector(
                host=resource.host,
                port=resource.port or 22,
                credentials=resource.credentials or {}
            )
        return connectors

    def _close_connectors(self, connectors: dict) -> None:
        """
        关闭所有连接器

        Args:
            connectors: 连接器字典
        """
        for name, connector in connectors.items():
            try:
                connector.close()
            except Exception as e:
                logger.warning(f"关闭连接器 {name} 失败: {e}")


_inspector: Optional[Inspector] = None


def get_inspector() -> Inspector:
    """获取全局巡检引擎实例"""
    global _inspector
    if _inspector is None:
        _inspector = Inspector()
    return _inspector