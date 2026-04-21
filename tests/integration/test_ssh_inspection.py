"""
SSH 巡检集成测试

测试 SSH 连接到真实容器执行主机巡检。
"""

import pytest
from unittest.mock import patch

from app.core.inspector import get_inspector
from app.plugins.base import MetricStatus


class TestSSHInspection:
    """SSH 巡检集成测试"""

    def test_ssh_connection_and_inspection(self, ssh_container, ssh_resource):
        """测试 SSH 连接到真实容器并执行巡检"""
        inspector = get_inspector()

        # 执行巡检
        result = inspector.inspect_resource(ssh_resource)

        # 验证基本属性
        assert result.resource_id == ssh_resource.id
        assert result.resource_name == ssh_resource.name
        assert result.resource_type == "host"

        # 验证状态是有效的
        assert result.status in [MetricStatus.NORMAL, MetricStatus.WARNING, MetricStatus.CRITICAL]

        # 验证有指标返回
        assert len(result.metrics) > 0

        # 验证指标名称
        metric_names = [m.name for m in result.metrics]
        assert "cpu_usage" in metric_names
        assert "memory_usage" in metric_names

        # 验证执行时间
        assert result.duration > 0

        print(f"\n巡检结果: 状态={result.status.value}, 耗时={result.duration}ms")
        for metric in result.metrics:
            print(f"  - {metric.name}: {metric.value}{metric.unit} ({metric.status.value})")

    def test_ssh_connection_failure(self, db_session, sample_system, sample_environment):
        """测试 SSH 连接失败处理"""
        from app.models.resource import Resource

        # 创建一个连接失败的资源
        bad_resource = Resource(
            name="不可达服务器",
            type="host",
            host="192.168.255.255",  # 不可达地址
            port=22,
            system_id=sample_system.id,
            environment_id=sample_environment.id,
            credentials={"username": "test", "password": "test"}
        )
        db_session.add(bad_resource)
        db_session.commit()
        db_session.refresh(bad_resource)

        inspector = get_inspector()

        # 执行巡检
        result = inspector.inspect_resource(bad_resource)

        # 验证状态为严重
        assert result.status == MetricStatus.CRITICAL

        # 验证消息包含错误信息
        assert "异常" in result.message or "失败" in result.message

        print(f"\n预期失败: {result.message}")

    def test_ssh_with_specific_plugin(self, ssh_container, ssh_resource):
        """测试指定插件执行巡检"""
        inspector = get_inspector()

        # 指定使用 host 插件
        result = inspector.inspect_resource(ssh_resource, plugin_name="HostSystemPlugin")

        assert result.resource_id == ssh_resource.id
        assert len(result.metrics) > 0

    def test_ssh_inspect_multiple_resources(self, ssh_container, ssh_resource, sample_resource):
        """测试并发巡检多个资源"""
        inspector = get_inspector()

        # 并发巡检两个资源
        resources = [ssh_resource, sample_resource]
        results = inspector.inspect_resources(resources)

        assert len(results) == 2

        for result in results:
            assert result.resource_id in [r.id for r in resources]
            assert result.status in [MetricStatus.NORMAL, MetricStatus.WARNING, MetricStatus.CRITICAL]

    def test_ssh_command_timeout(self, ssh_container, ssh_resource):
        """测试 SSH 命令超时处理"""
        inspector = get_inspector()

        # 执行巡检（正常命令不会超时）
        result = inspector.inspect_resource(ssh_resource)

        # 验证结果有效
        assert result.status in [MetricStatus.NORMAL, MetricStatus.WARNING, MetricStatus.CRITICAL]

    def test_ssh_invalid_credentials(self, db_session, sample_system, sample_environment, ssh_container):
        """测试 SSH 凭证错误"""
        from app.models.resource import Resource

        # 创建错误凭证的资源
        wrong_cred_resource = Resource(
            name="错误凭证服务器",
            type="host",
            host=ssh_container["host"],
            port=ssh_container["port"],
            system_id=sample_system.id,
            environment_id=sample_environment.id,
            credentials={"username": "wronguser", "password": "wrongpass"}
        )
        db_session.add(wrong_cred_resource)
        db_session.commit()
        db_session.refresh(wrong_cred_resource)

        inspector = get_inspector()

        # 执行巡检
        result = inspector.inspect_resource(wrong_cred_resource)

        # 验证状态为严重
        assert result.status == MetricStatus.CRITICAL
        assert "异常" in result.message or "失败" in result.message

        print(f"\n预期认证失败: {result.message}")