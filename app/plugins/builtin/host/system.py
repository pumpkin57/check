import logging
from app.plugins.base import (
    InspectionPlugin, InspectionResult, Metric, MetricStatus
)

logger = logging.getLogger(__name__)


class HostSystemPlugin(InspectionPlugin):
    """主机系统巡检插件"""

    name = "host_system"
    version = "1.0.0"
    resource_type = "host"

    # 默认阈值配置
    DEFAULT_THRESHOLDS = {
        "cpu_usage": {"warning": 80, "critical": 90},
        "memory_usage": {"warning": 85, "critical": 95},
        "disk_usage": {"warning": 85, "critical": 95},
    }

    def check(self, resource: dict, connectors: dict) -> InspectionResult:
        metrics = []

        ssh = connectors.get("ssh")
        if not ssh:
            return InspectionResult(
                resource_id=resource["id"],
                resource_name=resource["name"],
                resource_type=resource["type"],
                status=MetricStatus.CRITICAL,
                metrics=[],
                message="SSH连接器不可用"
            )

        if not ssh.connect():
            return InspectionResult(
                resource_id=resource["id"],
                resource_name=resource["name"],
                resource_type=resource["type"],
                status=MetricStatus.CRITICAL,
                metrics=[],
                message="SSH连接失败"
            )

        try:
            # 采集各指标
            metrics.append(self._check_cpu(ssh))
            metrics.append(self._check_memory(ssh))
            metrics.extend(self._check_disk(ssh))
            metrics.append(self._check_load(ssh))

            status = self._calculate_status(metrics)

            return InspectionResult(
                resource_id=resource["id"],
                resource_name=resource["name"],
                resource_type=resource["type"],
                status=status,
                metrics=metrics,
                message="巡检完成"
            )
        finally:
            ssh.close()

    def _check_cpu(self, ssh) -> Metric:
        """检查 CPU 使用率"""
        try:
            exit_code, stdout, stderr = ssh.execute(
                "top -bn1 | grep 'Cpu(s)' | awk '{print $8}' | cut -d'%' -f1"
            )
            if exit_code == 0 and stdout.strip():
                idle = float(stdout.strip())
                usage = 100 - idle
                status = self._get_status("cpu_usage", usage)
                return Metric(
                    name="cpu_usage",
                    value=round(usage, 2),
                    unit="%",
                    status=status,
                    threshold=self.DEFAULT_THRESHOLDS["cpu_usage"],
                    message=f"CPU使用率 {round(usage, 2)}%"
                )
        except Exception as e:
            logger.warning(f"获取CPU使用率失败: {e}")
        return Metric(name="cpu_usage", value=None, status=MetricStatus.CRITICAL, message="获取失败")

    def _check_memory(self, ssh) -> Metric:
        """检查内存使用率"""
        try:
            exit_code, stdout, stderr = ssh.execute("free | grep Mem")
            if exit_code == 0 and stdout.strip():
                parts = stdout.strip().split()
                total = int(parts[1])
                used = int(parts[2])
                usage = (used / total) * 100
                status = self._get_status("memory_usage", usage)
                return Metric(
                    name="memory_usage",
                    value=round(usage, 2),
                    unit="%",
                    status=status,
                    threshold=self.DEFAULT_THRESHOLDS["memory_usage"],
                    message=f"内存使用率 {round(usage, 2)}%"
                )
        except Exception as e:
            logger.warning(f"获取内存使用率失败: {e}")
        return Metric(name="memory_usage", value=None, status=MetricStatus.CRITICAL, message="获取失败")

    def _check_disk(self, ssh) -> list[Metric]:
        """检查磁盘使用率"""
        metrics = []
        try:
            exit_code, stdout, stderr = ssh.execute(
                "df -h | grep -v tmpfs | grep -v devtmpfs | tail -n +2"
            )
            if exit_code == 0:
                for line in stdout.strip().split('\n'):
                    if not line:
                        continue
                    parts = line.split()
                    if len(parts) >= 6:
                        mount = parts[5]
                        usage_str = parts[4].replace('%', '')
                        try:
                            usage = float(usage_str)
                            status = self._get_status("disk_usage", usage)
                            # 根目录特殊处理
                            metric_name = "disk_usage_root" if mount == "/" else f"disk_usage_{mount.replace('/', '_')}"
                            metrics.append(Metric(
                                name=metric_name,
                                value=usage,
                                unit="%",
                                status=status,
                                threshold=self.DEFAULT_THRESHOLDS["disk_usage"],
                                message=f"磁盘{mount} 使用率 {usage}%"
                            ))
                        except ValueError:
                            continue
        except Exception as e:
            logger.warning(f"获取磁盘使用率失败: {e}")
        return metrics

    def _check_load(self, ssh) -> Metric:
        """检查系统负载"""
        try:
            exit_code, stdout, stderr = ssh.execute(
                "cat /proc/loadavg | awk '{print $1, $2, $3}'"
            )
            if exit_code == 0 and stdout.strip():
                loads = stdout.strip().split()
                return Metric(
                    name="system_load",
                    value=[float(x) for x in loads],
                    unit="",
                    status=MetricStatus.NORMAL,
                    message=f"系统负载 1/5/15分钟: {'/'.join(loads)}"
                )
        except Exception as e:
            logger.warning(f"获取系统负载失败: {e}")
        return Metric(name="system_load", value=None, status=MetricStatus.CRITICAL, message="获取失败")

    def _get_status(self, metric_name: str, value: float) -> MetricStatus:
        """根据阈值判断状态"""
        threshold = self.DEFAULT_THRESHOLDS.get(metric_name, {})
        if value >= threshold.get("critical", 100):
            return MetricStatus.CRITICAL
        elif value >= threshold.get("warning", 80):
            return MetricStatus.WARNING
        return MetricStatus.NORMAL

    def _calculate_status(self, metrics: list[Metric]) -> MetricStatus:
        """计算整体状态"""
        for m in metrics:
            if m.status == MetricStatus.CRITICAL:
                return MetricStatus.CRITICAL
        for m in metrics:
            if m.status == MetricStatus.WARNING:
                return MetricStatus.WARNING
        return MetricStatus.NORMAL

    def get_metric_definitions(self) -> list[dict]:
        return [
            {"name": "cpu_usage", "description": "CPU使用率", "unit": "%", "default_threshold": self.DEFAULT_THRESHOLDS["cpu_usage"]},
            {"name": "memory_usage", "description": "内存使用率", "unit": "%", "default_threshold": self.DEFAULT_THRESHOLDS["memory_usage"]},
            {"name": "disk_usage", "description": "磁盘使用率", "unit": "%", "default_threshold": self.DEFAULT_THRESHOLDS["disk_usage"]},
            {"name": "system_load", "description": "系统负载(1/5/15分钟)", "unit": ""}
        ]