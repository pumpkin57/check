# tests/test_plugins/test_host_system.py
import pytest
from unittest.mock import Mock, patch, MagicMock

from app.plugins.base import MetricStatus, Metric
from app.plugins.builtin.host.system import HostSystemPlugin


@pytest.fixture
def plugin():
    """创建插件实例"""
    return HostSystemPlugin()


@pytest.fixture
def mock_ssh():
    """创建模拟 SSH 连接器"""
    ssh = Mock()
    ssh.connect.return_value = True
    ssh.execute.return_value = (0, "", "")
    ssh.close.return_value = None
    return ssh


@pytest.fixture
def resource():
    """创建测试资源"""
    return {
        "id": 1,
        "name": "test-server",
        "type": "host"
    }


class TestHostSystemPluginMetadata:
    """测试插件元数据"""

    def test_plugin_name(self, plugin):
        """测试插件名称"""
        assert plugin.name == "host_system"

    def test_plugin_version(self, plugin):
        """测试插件版本"""
        assert plugin.version == "1.0.0"

    def test_plugin_resource_type(self, plugin):
        """测试资源类型"""
        assert plugin.resource_type == "host"

    def test_default_thresholds(self, plugin):
        """测试默认阈值配置"""
        assert "cpu_usage" in plugin.DEFAULT_THRESHOLDS
        assert "memory_usage" in plugin.DEFAULT_THRESHOLDS
        assert "disk_usage" in plugin.DEFAULT_THRESHOLDS
        assert plugin.DEFAULT_THRESHOLDS["cpu_usage"]["warning"] == 80
        assert plugin.DEFAULT_THRESHOLDS["cpu_usage"]["critical"] == 90


class TestHostSystemPluginMetricDefinitions:
    """测试指标定义"""

    def test_get_metric_definitions(self, plugin):
        """测试获取指标定义"""
        definitions = plugin.get_metric_definitions()
        assert len(definitions) == 4

        metric_names = [d["name"] for d in definitions]
        assert "cpu_usage" in metric_names
        assert "memory_usage" in metric_names
        assert "disk_usage" in metric_names
        assert "system_load" in metric_names

    def test_metric_definitions_have_required_fields(self, plugin):
        """测试指标定义包含必要字段"""
        definitions = plugin.get_metric_definitions()
        for definition in definitions:
            assert "name" in definition
            assert "description" in definition
            assert "unit" in definition


class TestHostSystemPluginCheckCpu:
    """测试 CPU 检查"""

    def test_check_cpu_normal(self, plugin, mock_ssh):
        """测试 CPU 使用率正常情况"""
        # 模拟 top 命令输出: idle = 30.0, usage = 70.0
        mock_ssh.execute.return_value = (0, "30.0\n", "")

        metric = plugin._check_cpu(mock_ssh)

        assert metric.name == "cpu_usage"
        assert metric.value == 70.0
        assert metric.unit == "%"
        assert metric.status == MetricStatus.NORMAL

    def test_check_cpu_warning(self, plugin, mock_ssh):
        """测试 CPU 使用率警告情况"""
        # 模拟 idle = 15.0, usage = 85.0 (超过 warning 阈值 80)
        mock_ssh.execute.return_value = (0, "15.0\n", "")

        metric = plugin._check_cpu(mock_ssh)

        assert metric.value == 85.0
        assert metric.status == MetricStatus.WARNING

    def test_check_cpu_critical(self, plugin, mock_ssh):
        """测试 CPU 使用率严重情况"""
        # 模拟 idle = 5.0, usage = 95.0 (超过 critical 阈值 90)
        mock_ssh.execute.return_value = (0, "5.0\n", "")

        metric = plugin._check_cpu(mock_ssh)

        assert metric.value == 95.0
        assert metric.status == MetricStatus.CRITICAL

    def test_check_cpu_parse_failure(self, plugin, mock_ssh):
        """测试 CPU 解析失败"""
        mock_ssh.execute.return_value = (1, "", "error")

        metric = plugin._check_cpu(mock_ssh)

        assert metric.status == MetricStatus.CRITICAL
        assert metric.value is None
        assert metric.message == "获取失败"

    def test_check_cpu_empty_output(self, plugin, mock_ssh):
        """测试 CPU 空输出"""
        mock_ssh.execute.return_value = (0, "", "")

        metric = plugin._check_cpu(mock_ssh)

        assert metric.status == MetricStatus.CRITICAL


class TestHostSystemPluginCheckMemory:
    """测试内存检查"""

    def test_check_memory_normal(self, plugin, mock_ssh):
        """测试内存使用率正常情况"""
        # 模拟 free 命令输出: total=8192000, used=4096000, usage=50%
        mock_ssh.execute.return_value = (0, "Mem:        8192000  4096000  2048000  102400  2048000  4096000\n", "")

        metric = plugin._check_memory(mock_ssh)

        assert metric.name == "memory_usage"
        assert metric.value == 50.0
        assert metric.unit == "%"
        assert metric.status == MetricStatus.NORMAL

    def test_check_memory_warning(self, plugin, mock_ssh):
        """测试内存使用率警告情况"""
        # 模拟 usage = 90% (超过 warning 阈值 85)
        mock_ssh.execute.return_value = (0, "Mem:        8192000  7372800  819200  102400  204800  819200\n", "")

        metric = plugin._check_memory(mock_ssh)

        assert metric.status == MetricStatus.WARNING

    def test_check_memory_critical(self, plugin, mock_ssh):
        """测试内存使用率严重情况"""
        # 模拟 usage = 98% (超过 critical 阈值 95)
        mock_ssh.execute.return_value = (0, "Mem:        8192000  8028160  163840  10240  20480  81920\n", "")

        metric = plugin._check_memory(mock_ssh)

        assert metric.status == MetricStatus.CRITICAL

    def test_check_memory_failure(self, plugin, mock_ssh):
        """测试内存获取失败"""
        mock_ssh.execute.return_value = (1, "", "error")

        metric = plugin._check_memory(mock_ssh)

        assert metric.status == MetricStatus.CRITICAL
        assert metric.value is None


class TestHostSystemPluginCheckDisk:
    """测试磁盘检查"""

    def test_check_disk_normal(self, plugin, mock_ssh):
        """测试磁盘使用率正常情况"""
        df_output = "/dev/sda1       100G   50G   50G  50% /\n"
        mock_ssh.execute.return_value = (0, df_output, "")

        metrics = plugin._check_disk(mock_ssh)

        assert len(metrics) == 1
        assert metrics[0].name == "disk_usage_root"
        assert metrics[0].value == 50.0
        assert metrics[0].status == MetricStatus.NORMAL

    def test_check_disk_multiple_partitions(self, plugin, mock_ssh):
        """测试多个磁盘分区"""
        df_output = "/dev/sda1       100G   85G   15G  85% /\n/dev/sda2       200G  190G   10G  95% /data\n"
        mock_ssh.execute.return_value = (0, df_output, "")

        metrics = plugin._check_disk(mock_ssh)

        assert len(metrics) == 2
        # 第一个分区是警告
        assert metrics[0].status == MetricStatus.WARNING
        # 第二个分区是严重
        assert metrics[1].status == MetricStatus.CRITICAL

    def test_check_disk_empty_output(self, plugin, mock_ssh):
        """测试磁盘空输出"""
        mock_ssh.execute.return_value = (0, "", "")

        metrics = plugin._check_disk(mock_ssh)

        assert len(metrics) == 0

    def test_check_disk_failure(self, plugin, mock_ssh):
        """测试磁盘获取失败"""
        mock_ssh.execute.return_value = (1, "", "error")

        metrics = plugin._check_disk(mock_ssh)

        assert len(metrics) == 0


class TestHostSystemPluginCheckLoad:
    """测试系统负载检查"""

    def test_check_load_normal(self, plugin, mock_ssh):
        """测试系统负载正常情况"""
        mock_ssh.execute.return_value = (0, "0.5 0.8 1.0\n", "")

        metric = plugin._check_load(mock_ssh)

        assert metric.name == "system_load"
        assert metric.value == [0.5, 0.8, 1.0]
        assert metric.status == MetricStatus.NORMAL

    def test_check_load_failure(self, plugin, mock_ssh):
        """测试系统负载获取失败"""
        mock_ssh.execute.return_value = (1, "", "error")

        metric = plugin._check_load(mock_ssh)

        assert metric.status == MetricStatus.CRITICAL
        assert metric.value is None


class TestHostSystemPluginStatusCalculation:
    """测试状态计算"""

    def test_get_status_normal(self, plugin):
        """测试正常状态判断"""
        status = plugin._get_status("cpu_usage", 50.0)
        assert status == MetricStatus.NORMAL

    def test_get_status_warning(self, plugin):
        """测试警告状态判断"""
        status = plugin._get_status("cpu_usage", 85.0)
        assert status == MetricStatus.WARNING

    def test_get_status_critical(self, plugin):
        """测试严重状态判断"""
        status = plugin._get_status("cpu_usage", 95.0)
        assert status == MetricStatus.CRITICAL

    def test_get_status_boundary_warning(self, plugin):
        """测试警告边界值"""
        # 正好等于 warning 阈值
        status = plugin._get_status("cpu_usage", 80.0)
        assert status == MetricStatus.WARNING

    def test_get_status_boundary_critical(self, plugin):
        """测试严重边界值"""
        # 正好等于 critical 阈值
        status = plugin._get_status("cpu_usage", 90.0)
        assert status == MetricStatus.CRITICAL

    def test_calculate_status_all_normal(self, plugin):
        """测试所有指标正常时整体状态"""
        metrics = [
            Metric(name="cpu", value=50, status=MetricStatus.NORMAL),
            Metric(name="mem", value=50, status=MetricStatus.NORMAL),
        ]
        status = plugin._calculate_status(metrics)
        assert status == MetricStatus.NORMAL

    def test_calculate_status_has_warning(self, plugin):
        """测试有警告指标时整体状态"""
        metrics = [
            Metric(name="cpu", value=50, status=MetricStatus.NORMAL),
            Metric(name="mem", value=90, status=MetricStatus.WARNING),
        ]
        status = plugin._calculate_status(metrics)
        assert status == MetricStatus.WARNING

    def test_calculate_status_has_critical(self, plugin):
        """测试有严重指标时整体状态"""
        metrics = [
            Metric(name="cpu", value=95, status=MetricStatus.CRITICAL),
            Metric(name="mem", value=90, status=MetricStatus.WARNING),
        ]
        status = plugin._calculate_status(metrics)
        assert status == MetricStatus.CRITICAL

    def test_calculate_status_critical_priority(self, plugin):
        """测试严重状态优先于警告"""
        metrics = [
            Metric(name="cpu", value=95, status=MetricStatus.CRITICAL),
            Metric(name="mem", value=90, status=MetricStatus.WARNING),
            Metric(name="disk", value=50, status=MetricStatus.NORMAL),
        ]
        status = plugin._calculate_status(metrics)
        assert status == MetricStatus.CRITICAL


class TestHostSystemPluginFullCheck:
    """测试完整巡检流程"""

    def test_check_without_ssh_connector(self, plugin, resource):
        """测试没有 SSH 连接器的情况"""
        result = plugin.check(resource, {})

        assert result.resource_id == 1
        assert result.status == MetricStatus.CRITICAL
        assert result.message == "SSH连接器不可用"
        assert len(result.metrics) == 0

    def test_check_ssh_connection_failure(self, plugin, resource):
        """测试 SSH 连接失败"""
        mock_ssh = Mock()
        mock_ssh.connect.return_value = False

        result = plugin.check(resource, {"ssh": mock_ssh})

        assert result.status == MetricStatus.CRITICAL
        assert result.message == "SSH连接失败"
        assert len(result.metrics) == 0
        mock_ssh.connect.assert_called_once()

    def test_check_full_success(self, plugin, resource):
        """测试完整巡检成功"""
        mock_ssh = Mock()
        mock_ssh.connect.return_value = True

        # 设置不同的返回值
        def mock_execute(command):
            if "Cpu" in command:
                return (0, "50.0\n", "")  # CPU idle 50%, usage 50%
            elif "Mem" in command:
                return (0, "Mem:        8192000  4096000  2048000  102400  2048000  4096000\n", "")
            elif "df" in command:
                return (0, "/dev/sda1       100G   50G   50G  50% /\n", "")
            elif "loadavg" in command:
                return (0, "0.5 0.8 1.0\n", "")
            return (0, "", "")

        mock_ssh.execute.side_effect = mock_execute
        mock_ssh.close.return_value = None

        result = plugin.check(resource, {"ssh": mock_ssh})

        assert result.resource_id == 1
        assert result.resource_name == "test-server"
        assert result.resource_type == "host"
        assert result.status == MetricStatus.NORMAL
        assert result.message == "巡检完成"
        assert len(result.metrics) == 4  # cpu, memory, disk, load

        mock_ssh.close.assert_called_once()

    def test_check_closes_ssh_on_exception(self, plugin, resource):
        """测试异常时关闭 SSH 连接"""
        mock_ssh = Mock()
        mock_ssh.connect.return_value = True
        mock_ssh.execute.side_effect = Exception("Test error")
        mock_ssh.close.return_value = None

        # 由于 execute 会抛出异常，_check_cpu 会捕获并返回 CRITICAL 状态的 metric
        result = plugin.check(resource, {"ssh": mock_ssh})

        # SSH 仍然应该被关闭
        mock_ssh.close.assert_called_once()

    def test_check_with_critical_cpu(self, plugin, resource):
        """测试 CPU 严重时整体状态为严重"""
        mock_ssh = Mock()
        mock_ssh.connect.return_value = True

        def mock_execute(command):
            if "Cpu" in command:
                return (0, "5.0\n", "")  # CPU idle 5%, usage 95% - critical
            elif "Mem" in command:
                return (0, "Mem:        8192000  4096000  2048000  102400  2048000  4096000\n", "")
            elif "df" in command:
                return (0, "/dev/sda1       100G   50G   50G  50% /\n", "")
            elif "loadavg" in command:
                return (0, "0.5 0.8 1.0\n", "")
            return (0, "", "")

        mock_ssh.execute.side_effect = mock_execute
        mock_ssh.close.return_value = None

        result = plugin.check(resource, {"ssh": mock_ssh})

        assert result.status == MetricStatus.CRITICAL


class TestHostSystemPluginValidateConfig:
    """测试配置验证"""

    def test_validate_config_default(self, plugin):
        """测试默认配置验证"""
        assert plugin.validate_config({}) is True

    def test_validate_config_with_values(self, plugin):
        """测试带值的配置验证"""
        config = {
            "thresholds": {
                "cpu_usage": {"warning": 70, "critical": 85}
            }
        }
        assert plugin.validate_config(config) is True