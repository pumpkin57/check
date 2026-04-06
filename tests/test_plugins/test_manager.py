"""插件管理器测试"""

import pytest
from app.plugins.manager import PluginManager, get_plugin_manager
from app.plugins.base import InspectionPlugin, InspectionResult, MetricStatus


class MockPlugin(InspectionPlugin):
    """测试用插件"""
    name = "mock_plugin"
    version = "1.0.0"
    resource_type = "mock"

    def check(self, resource, connectors):
        return InspectionResult(
            resource_id=resource["id"],
            resource_name=resource["name"],
            resource_type=resource["type"],
            status=MetricStatus.NORMAL,
            metrics=[]
        )


def test_plugin_manager_initialization():
    """测试插件管理器初始化"""
    manager = PluginManager()
    assert manager._plugins == {}
    assert manager._type_mapping == {}


def test_plugin_manager_custom_dirs():
    """测试自定义插件目录"""
    manager = PluginManager(plugin_dirs=["custom/plugins"])
    assert "custom/plugins" in manager.plugin_dirs


def test_plugin_manager_get_plugin_empty():
    """测试获取不存在的插件"""
    manager = PluginManager()
    assert manager.get_plugin("nonexistent") is None


def test_plugin_manager_get_plugins_by_type_empty():
    """测试获取不存在类型的插件"""
    manager = PluginManager()
    assert manager.get_plugins_by_type("nonexistent") == []


def test_plugin_manager_list_plugins_empty():
    """测试列出空插件列表"""
    manager = PluginManager()
    assert manager.list_plugins() == []


def test_plugin_manager_reload():
    """测试重新加载插件"""
    manager = PluginManager()
    manager._plugins["test"] = MockPlugin()

    manager.reload()

    # reload 后应该发现实际的插件（host_system）
    assert "test" not in manager._plugins  # 之前手动添加的应该被清除
    assert "host_system" in manager._plugins  # 应该发现真正的插件
    assert "host" in manager._type_mapping


def test_plugin_manager_global_instance():
    """测试全局单例"""
    # Reset the global instance first
    import app.plugins.manager as manager_module
    manager_module._plugin_manager = None

    manager1 = get_plugin_manager()
    manager2 = get_plugin_manager()

    assert manager1 is manager2

    # Cleanup after test
    manager_module._plugin_manager = None