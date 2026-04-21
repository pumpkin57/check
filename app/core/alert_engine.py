"""
告警引擎模块

根据巡检结果匹配告警规则，生成告警记录。
"""

from typing import Optional

from sqlalchemy.orm import Session

from app.database import SyncSessionLocal
from app.models.alert import Alert, AlertRule
from app.models.inspection import InspectionResult
from app.plugins.base import Metric


class AlertEngine:
    """告警引擎"""

    _instance: Optional["AlertEngine"] = None

    def __new__(cls) -> "AlertEngine":
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def check_result(self, db: Session, result: InspectionResult) -> list[Alert]:
        """
        根据巡检结果匹配告警规则

        Args:
            db: 数据库会话
            result: 巡检结果（数据库模型）

        Returns:
            list[Alert]: 生成的告警列表
        """
        # 1. 查询所有启用的 AlertRule
        rules = db.query(AlertRule).filter(AlertRule.enabled == True).all()

        if not rules:
            return []

        # 2. 解析 result.metrics (JSON格式)
        metrics_data = result.metrics or []
        alerts = []

        # 3. 遍历每个 metric，匹配规则
        for metric_dict in metrics_data:
            metric = Metric(**metric_dict) if isinstance(metric_dict, dict) else metric_dict

            for rule in rules:
                # 匹配 metric_name
                if rule.metric_name != metric.name:
                    continue

                # 匹配 resource_type (如果规则指定了)
                if rule.resource_type:
                    # 获取资源的类型
                    resource_type = self._get_resource_type(db, result.resource_id)
                    if resource_type and rule.resource_type != resource_type:
                        continue

                # 评估条件
                if self._evaluate_condition(metric.value, rule.operator, rule.threshold):
                    # 创建告警记录
                    alert = self._create_alert(result, rule, metric)
                    alerts.append(alert)

        # 4. 保存告警到数据库
        if alerts:
            db.add_all(alerts)
            db.commit()
            for alert in alerts:
                db.refresh(alert)

        return alerts

    def _get_resource_type(self, db: Session, resource_id: int) -> Optional[str]:
        """
        获取资源类型

        Args:
            db: 数据库会话
            resource_id: 资源ID

        Returns:
            Optional[str]: 资源类型
        """
        from app.models.resource import Resource

        resource = db.query(Resource).filter(Resource.id == resource_id).first()
        return resource.type if resource else None

    def _evaluate_condition(
        self,
        value: float | int | str | list | None,
        operator: str,
        threshold: float,
    ) -> bool:
        """
        评估单个条件

        Args:
            value: 指标值
            operator: 操作符 (>, <, >=, <=, ==, !=)
            threshold: 阈值

        Returns:
            bool: 条件是否满足
        """
        # 处理 None 值
        if value is None:
            return False

        # 处理 list 类型（不支持比较）
        if isinstance(value, list):
            return False

        # 转换为数值进行比较
        try:
            numeric_value = float(value)
        except (ValueError, TypeError):
            # 字符串无法转换为数值时，进行字符串比较
            if isinstance(value, str) and isinstance(threshold, str):
                return self._compare_str(value, operator, threshold)
            return False

        numeric_threshold = float(threshold)

        # 根据操作符进行比较
        operators = {
            ">": lambda a, b: a > b,
            "<": lambda a, b: a < b,
            ">=": lambda a, b: a >= b,
            "<=": lambda a, b: a <= b,
            "==": lambda a, b: a == b,
            "!=": lambda a, b: a != b,
        }

        compare_func = operators.get(operator)
        if compare_func is None:
            return False

        return compare_func(numeric_value, numeric_threshold)

    def _compare_str(self, value: str, operator: str, threshold: str) -> bool:
        """
        字符串比较

        Args:
            value: 字符串值
            operator: 操作符
            threshold: 阈值字符串

        Returns:
            bool: 比较结果
        """
        operators = {
            "==": lambda a, b: a == b,
            "!=": lambda a, b: a != b,
        }

        compare_func = operators.get(operator)
        if compare_func is None:
            # 字符串不支持 > < 等操作符
            return False

        return compare_func(value, threshold)

    def _create_alert(
        self,
        result: InspectionResult,
        rule: AlertRule,
        metric: Metric,
    ) -> Alert:
        """
        创建告警记录

        Args:
            result: 巡检结果
            rule: 告警规则
            metric: 指标数据

        Returns:
            Alert: 告警记录
        """
        # 获取资源名称
        resource_name = self._get_resource_name(result)

        # 构建告警内容
        value_str = f"{metric.value}"
        if metric.unit:
            value_str = f"{metric.value}{metric.unit}"

        content = (
            f"{resource_name} {metric.name} {value_str} "
            f"超过阈值 {rule.threshold}"
        )

        return Alert(
            result_id=result.id,
            level=rule.level,
            content=content,
        )

    def _get_resource_name(self, result: InspectionResult) -> str:
        """
        获取资源名称

        Args:
            result: 巡检结果

        Returns:
            str: 资源名称
        """
        # 优先使用 resource_name 属性（dataclass 类型）
        resource_name = getattr(result, 'resource_name', None)
        if resource_name and not isinstance(resource_name, property):
            return resource_name

        # 从关联的 resource 获取名称（数据库模型类型）
        resource = getattr(result, 'resource', None)
        if resource is not None:
            return resource.name

        return f"资源#{result.resource_id}"


# 全局告警引擎实例
_alert_engine: Optional[AlertEngine] = None


def get_alert_engine() -> AlertEngine:
    """
    获取全局告警引擎实例（单例）

    Returns:
        AlertEngine: 告警引擎实例
    """
    global _alert_engine
    if _alert_engine is None:
        _alert_engine = AlertEngine()
    return _alert_engine