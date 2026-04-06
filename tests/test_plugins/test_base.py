import pytest
from app.plugins.base import MetricStatus, Metric, InspectionResult, InspectionPlugin


def test_metric_status_values():
    """测试指标状态枚举值"""
    assert MetricStatus.NORMAL == "normal"
    assert MetricStatus.WARNING == "warning"
    assert MetricStatus.CRITICAL == "critical"


def test_metric_creation():
    """测试指标创建"""
    metric = Metric(
        name="cpu_usage",
        value=75.5,
        unit="%",
        status=MetricStatus.WARNING,
        threshold={"warning": 80, "critical": 90},
        message="CPU使用率 75.5%"
    )
    assert metric.name == "cpu_usage"
    assert metric.value == 75.5
    assert metric.unit == "%"
    assert metric.status == MetricStatus.WARNING


def test_metric_default_values():
    """测试指标默认值"""
    metric = Metric(name="test", value=100)
    assert metric.unit == ""
    assert metric.status == MetricStatus.NORMAL
    assert metric.threshold is None
    assert metric.message == ""


def test_inspection_result_creation():
    """测试巡检结果创建"""
    result = InspectionResult(
        resource_id=1,
        resource_name="server1",
        resource_type="host",
        status=MetricStatus.NORMAL,
        metrics=[Metric(name="cpu", value=50)]
    )
    assert result.resource_id == 1
    assert result.status == MetricStatus.NORMAL
    assert len(result.metrics) == 1
    assert result.message == ""
    assert result.duration == 0


def test_inspection_plugin_is_abstract():
    """测试插件基类是抽象类"""
    with pytest.raises(TypeError):
        InspectionPlugin()


def test_inspection_plugin_subclass():
    """测试插件子类实现"""
    class TestPlugin(InspectionPlugin):
        name = "test_plugin"
        version = "1.0.0"
        resource_type = "test"

        def check(self, resource, connectors):
            return InspectionResult(
                resource_id=resource["id"],
                resource_name=resource["name"],
                resource_type=resource["type"],
                status=MetricStatus.NORMAL,
                metrics=[]
            )

    plugin = TestPlugin()
    assert plugin.name == "test_plugin"
    assert plugin.version == "1.0.0"
    assert plugin.resource_type == "test"
    assert plugin.get_metric_definitions() == []
    assert plugin.validate_config({}) is True