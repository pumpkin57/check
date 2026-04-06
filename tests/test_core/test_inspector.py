"""
巡检引擎测试
"""

import pytest
from unittest.mock import Mock, patch

from app.core.inspector import Inspector
from app.plugins.base import InspectionPlugin, InspectionResult, MetricStatus, Metric


class MockHostPlugin(InspectionPlugin):
    """用于测试的 Mock 主机插件"""

    name = "mock_host"
    version = "1.0.0"
    resource_type = "host"

    def check(self, resource, connectors):
        return InspectionResult(
            resource_id=resource["id"],
            resource_name=resource["name"],
            resource_type=resource["type"],
            status=MetricStatus.NORMAL,
            metrics=[Metric(name="cpu_usage", value=50, unit="%")]
        )


class MockExceptionPlugin(InspectionPlugin):
    """用于测试异常情况的 Mock 插件"""

    name = "mock_exception"
    version = "1.0.0"
    resource_type = "host"

    def check(self, resource, connectors):
        raise RuntimeError("模拟插件执行错误")


@pytest.fixture
def mock_resource():
    """创建 Mock 资源对象"""
    resource = Mock()
    resource.id = 1
    resource.name = "test-server"
    resource.type = "host"
    resource.host = "192.168.1.100"
    resource.port = 22
    resource.credentials = {"username": "root", "password": "test"}
    resource.tags = {}
    return resource


@pytest.fixture
def mock_resources():
    """创建多个 Mock 资源对象"""
    resources = []
    for i in range(3):
        resource = Mock()
        resource.id = i + 1
        resource.name = f"test-server-{i + 1}"
        resource.type = "host"
        resource.host = f"192.168.1.{100 + i}"
        resource.port = 22
        resource.credentials = {"username": "root", "password": "test"}
        resource.tags = {}
        resources.append(resource)
    return resources


class TestInspector:
    """巡检引擎测试类"""

    def test_inspector_initialization(self):
        """测试巡检引擎初始化"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            inspector = Inspector(max_workers=5)
            assert inspector.max_workers == 5
            assert inspector.plugin_manager == mock_pm

    def test_inspector_default_max_workers(self):
        """测试默认最大工作线程数"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            assert inspector.max_workers == 10

    def test_inspect_resource_no_plugin(self, mock_resource):
        """测试找不到插件时的处理"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_pm.get_plugins_by_type.return_value = []
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            result = inspector.inspect_resource(mock_resource)

            assert result.resource_id == 1
            assert result.resource_name == "test-server"
            assert result.resource_type == "host"
            assert result.status == MetricStatus.CRITICAL
            assert "未找到适用于资源类型" in result.message
            assert len(result.metrics) == 0

    def test_inspect_resource_with_plugin(self, mock_resource):
        """测试正常巡检流程"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_pm.get_plugins_by_type.return_value = [MockHostPlugin()]
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            result = inspector.inspect_resource(mock_resource)

            assert result.resource_id == 1
            assert result.resource_name == "test-server"
            assert result.status == MetricStatus.NORMAL
            assert len(result.metrics) == 1
            assert result.metrics[0].name == "cpu_usage"
            assert result.metrics[0].value == 50
            assert result.duration >= 0

    def test_inspect_resource_with_plugin_name(self, mock_resource):
        """测试指定插件名称的巡检"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_pm.get_plugin.return_value = MockHostPlugin()
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            result = inspector.inspect_resource(mock_resource, plugin_name="mock_host")

            mock_pm.get_plugin.assert_called_once_with("mock_host")
            assert result.status == MetricStatus.NORMAL

    def test_inspect_resource_plugin_not_found(self, mock_resource):
        """测试指定插件不存在的情况"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_pm.get_plugin.return_value = None
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            result = inspector.inspect_resource(mock_resource, plugin_name="non_existent")

            assert result.status == MetricStatus.CRITICAL
            assert "未找到适用于资源类型" in result.message

    def test_inspect_resource_exception_handling(self, mock_resource):
        """测试插件执行异常的处理"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_pm.get_plugins_by_type.return_value = [MockExceptionPlugin()]
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            result = inspector.inspect_resource(mock_resource)

            assert result.status == MetricStatus.CRITICAL
            assert "巡检执行异常" in result.message
            assert "模拟插件执行错误" in result.message

    def test_inspect_resources_concurrent(self, mock_resources):
        """测试并发巡检多个资源"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_pm.get_plugins_by_type.return_value = [MockHostPlugin()]
            mock_get_pm.return_value = mock_pm

            inspector = Inspector(max_workers=3)
            results = inspector.inspect_resources(mock_resources)

            assert len(results) == 3
            for result in results:
                assert result.status == MetricStatus.NORMAL
                assert len(result.metrics) == 1

    def test_inspect_resources_empty_list(self):
        """测试空资源列表"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            results = inspector.inspect_resources([])

            assert len(results) == 0

    def test_create_connectors_host_type(self, mock_resource):
        """测试为主机类型资源创建连接器"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            connectors = inspector._create_connectors(mock_resource)

            assert "ssh" in connectors
            assert hasattr(connectors["ssh"], "execute")

    def test_create_connectors_middleware_type(self):
        """测试为中间件类型资源创建连接器"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            resource = Mock()
            resource.type = "middleware"
            resource.host = "192.168.1.100"
            resource.port = 22
            resource.credentials = {}

            inspector = Inspector()
            connectors = inspector._create_connectors(resource)

            assert "ssh" in connectors

    def test_create_connectors_other_type(self):
        """测试为其他类型资源创建连接器"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            resource = Mock()
            resource.type = "database"
            resource.host = "192.168.1.100"
            resource.port = 3306
            resource.credentials = {}

            inspector = Inspector()
            connectors = inspector._create_connectors(resource)

            assert len(connectors) == 0

    def test_close_connectors(self):
        """测试关闭连接器"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()

            mock_connector = Mock()
            connectors = {"ssh": mock_connector}

            inspector._close_connectors(connectors)

            mock_connector.close.assert_called_once()

    def test_close_connectors_with_exception(self):
        """测试关闭连接器时的异常处理"""
        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()

            mock_connector = Mock()
            mock_connector.close.side_effect = Exception("关闭失败")
            connectors = {"ssh": mock_connector}

            # 不应抛出异常
            inspector._close_connectors(connectors)

            mock_connector.close.assert_called_once()

    def test_resource_with_none_credentials(self, mock_resource):
        """测试资源凭据为 None 的情况"""
        mock_resource.credentials = None

        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_pm.get_plugins_by_type.return_value = [MockHostPlugin()]
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            result = inspector.inspect_resource(mock_resource)

            assert result.status == MetricStatus.NORMAL

    def test_resource_with_none_tags(self, mock_resource):
        """测试资源标签为 None 的情况"""
        mock_resource.tags = None

        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_pm.get_plugins_by_type.return_value = [MockHostPlugin()]
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            result = inspector.inspect_resource(mock_resource)

            assert result.status == MetricStatus.NORMAL

    def test_resource_with_none_port(self, mock_resource):
        """测试资源端口为 None 的情况"""
        mock_resource.port = None

        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_pm.get_plugins_by_type.return_value = [MockHostPlugin()]
            mock_get_pm.return_value = mock_pm

            inspector = Inspector()
            result = inspector.inspect_resource(mock_resource)

            assert result.status == MetricStatus.NORMAL


class TestGetInspector:
    """测试全局巡检引擎实例获取"""

    def test_get_inspector_singleton(self):
        """测试获取单例实例"""
        import app.core.inspector as inspector_module
        inspector_module._inspector = None  # 重置全局实例

        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            inspector1 = inspector_module.get_inspector()
            inspector2 = inspector_module.get_inspector()

            assert inspector1 is inspector2

    def test_get_inspector_creates_new_instance(self):
        """测试首次获取创建新实例"""
        import app.core.inspector as inspector_module
        inspector_module._inspector = None  # 重置全局实例

        with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
            mock_pm = Mock()
            mock_get_pm.return_value = mock_pm

            inspector = inspector_module.get_inspector()

            assert inspector is not None
            assert isinstance(inspector, Inspector)