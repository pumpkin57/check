"""
告警引擎测试
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session

from app.core.alert_engine import AlertEngine, get_alert_engine
from app.database import Base, SyncSessionLocal
from app.models.alert import AlertRule, Alert
from app.models.inspection import InspectionTask, InspectionResult
from app.models.resource import Resource
from app.models.system import System, Environment
from app.plugins.base import Metric


@pytest.fixture
def db():
    """创建测试数据库会话"""
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    session = SyncSessionLocal()
    # 测试开始前清理所有数据
    session.query(Alert).delete()
    session.query(AlertRule).delete()
    session.query(InspectionResult).delete()
    session.query(InspectionTask).delete()
    session.query(Resource).delete()
    session.query(Environment).delete()
    session.query(System).delete()
    session.commit()
    yield session
    # 测试结束后也清理
    session.query(Alert).delete()
    session.query(AlertRule).delete()
    session.query(InspectionResult).delete()
    session.query(InspectionTask).delete()
    session.query(Resource).delete()
    session.query(Environment).delete()
    session.query(System).delete()
    session.commit()
    session.close()


@pytest.fixture
def sample_system(db: Session):
    """创建测试系统"""
    system = System(name="测试系统")
    db.add(system)
    db.commit()
    return system


@pytest.fixture
def sample_environment(db: Session, sample_system: System):
    """创建测试环境"""
    env = Environment(name="生产环境", system_id=sample_system.id)
    db.add(env)
    db.commit()
    return env


@pytest.fixture
def sample_resource(db: Session, sample_system: System, sample_environment: Environment):
    """创建测试资源"""
    resource = Resource(
        name="test-server",
        type="host",
        host="192.168.1.100",
        port=22,
        system_id=sample_system.id,
        environment_id=sample_environment.id,
    )
    db.add(resource)
    db.commit()
    return resource


@pytest.fixture
def sample_task(db: Session, sample_resource: Resource):
    """创建测试巡检任务"""
    task = InspectionTask(
        name="主机巡检",
        resource_id=sample_resource.id,
        inspection_type="host",
    )
    db.add(task)
    db.commit()
    return task


@pytest.fixture
def sample_result(db: Session, sample_task: InspectionTask, sample_resource: Resource):
    """创建测试巡检结果"""
    result = InspectionResult(
        task_id=sample_task.id,
        resource_id=sample_resource.id,
        status="warning",
        metrics=[
            {"name": "cpu_usage", "value": 85.0, "unit": "%"},
            {"name": "memory_usage", "value": 70.0, "unit": "%"},
            {"name": "disk_usage", "value": 90.0, "unit": "%"},
        ],
    )
    db.add(result)
    db.commit()
    return result


@pytest.fixture
def sample_alert_rule(db: Session):
    """创建测试告警规则"""
    rule = AlertRule(
        name="CPU使用率告警",
        resource_type="host",
        metric_name="cpu_usage",
        operator=">",
        threshold=80.0,
        level="warning",
        enabled=True,
    )
    db.add(rule)
    db.commit()
    return rule


@pytest.fixture
def disabled_alert_rule(db: Session):
    """创建禁用的告警规则"""
    rule = AlertRule(
        name="禁用规则",
        resource_type="host",
        metric_name="cpu_usage",
        operator=">",
        threshold=50.0,
        level="critical",
        enabled=False,
    )
    db.add(rule)
    db.commit()
    return rule


class TestAlertEngineSingleton:
    """测试告警引擎单例模式"""

    def test_singleton_pattern(self):
        """测试单例模式"""
        engine1 = AlertEngine()
        engine2 = AlertEngine()
        assert engine1 is engine2

    def test_get_alert_engine_singleton(self):
        """测试获取全局单例"""
        import app.core.alert_engine as alert_engine_module
        alert_engine_module._alert_engine = None  # 重置全局实例

        engine1 = get_alert_engine()
        engine2 = get_alert_engine()

        assert engine1 is engine2
        assert isinstance(engine1, AlertEngine)


class TestEvaluateCondition:
    """测试条件评估"""

    def test_operator_greater_than(self):
        """测试大于操作符"""
        engine = AlertEngine()
        assert engine._evaluate_condition(85, ">", 80) is True
        assert engine._evaluate_condition(75, ">", 80) is False
        assert engine._evaluate_condition(80, ">", 80) is False

    def test_operator_less_than(self):
        """测试小于操作符"""
        engine = AlertEngine()
        assert engine._evaluate_condition(75, "<", 80) is True
        assert engine._evaluate_condition(85, "<", 80) is False
        assert engine._evaluate_condition(80, "<", 80) is False

    def test_operator_greater_equal(self):
        """测试大于等于操作符"""
        engine = AlertEngine()
        assert engine._evaluate_condition(85, ">=", 80) is True
        assert engine._evaluate_condition(80, ">=", 80) is True
        assert engine._evaluate_condition(75, ">=", 80) is False

    def test_operator_less_equal(self):
        """测试小于等于操作符"""
        engine = AlertEngine()
        assert engine._evaluate_condition(75, "<=", 80) is True
        assert engine._evaluate_condition(80, "<=", 80) is True
        assert engine._evaluate_condition(85, "<=", 80) is False

    def test_operator_equal(self):
        """测试等于操作符"""
        engine = AlertEngine()
        assert engine._evaluate_condition(80, "==", 80) is True
        assert engine._evaluate_condition(85, "==", 80) is False

    def test_operator_not_equal(self):
        """测试不等于操作符"""
        engine = AlertEngine()
        assert engine._evaluate_condition(85, "!=", 80) is True
        assert engine._evaluate_condition(80, "!=", 80) is False

    def test_none_value(self):
        """测试 None 值"""
        engine = AlertEngine()
        assert engine._evaluate_condition(None, ">", 80) is False

    def test_list_value(self):
        """测试列表值（不支持）"""
        engine = AlertEngine()
        assert engine._evaluate_condition([1, 2, 3], ">", 80) is False

    def test_string_value_numeric(self):
        """测试字符串数值"""
        engine = AlertEngine()
        assert engine._evaluate_condition("85", ">", 80) is True
        assert engine._evaluate_condition("75", "<", 80) is True

    def test_string_value_non_numeric(self):
        """测试非数值字符串"""
        engine = AlertEngine()
        # 非数值字符串无法与数值阈值比较
        assert engine._evaluate_condition("error", "==", "error") is True
        assert engine._evaluate_condition("error", "!=", "ok") is True

    def test_invalid_operator(self):
        """测试无效操作符"""
        engine = AlertEngine()
        assert engine._evaluate_condition(85, "invalid", 80) is False

    def test_float_values(self):
        """测试浮点数值"""
        engine = AlertEngine()
        assert engine._evaluate_condition(85.5, ">", 80.0) is True
        assert engine._evaluate_condition(79.9, "<", 80.0) is True


class TestCheckResult:
    """测试巡检结果检查"""

    def test_check_result_with_matching_rule(
        self,
        db: Session,
        sample_result: InspectionResult,
        sample_alert_rule: AlertRule,
    ):
        """测试匹配告警规则"""
        engine = AlertEngine()
        alerts = engine.check_result(db, sample_result)

        assert len(alerts) == 1
        assert alerts[0].level == "warning"
        assert "cpu_usage" in alerts[0].content
        assert "test-server" in alerts[0].content
        assert alerts[0].result_id == sample_result.id

    def test_check_result_no_matching_rule(
        self,
        db: Session,
        sample_result: InspectionResult,
    ):
        """测试没有匹配的告警规则"""
        # 创建一个不匹配的规则
        rule = AlertRule(
            name="内存使用率告警",
            resource_type="host",
            metric_name="memory_usage",
            operator=">",
            threshold=95.0,  # 阈值太高，不会触发
            level="critical",
            enabled=True,
        )
        db.add(rule)
        db.commit()

        engine = AlertEngine()
        alerts = engine.check_result(db, sample_result)

        assert len(alerts) == 0

    def test_check_result_disabled_rule_ignored(
        self,
        db: Session,
        sample_result: InspectionResult,
        disabled_alert_rule: AlertRule,
    ):
        """测试禁用的规则被忽略"""
        engine = AlertEngine()
        alerts = engine.check_result(db, sample_result)

        # 禁用的规则不应触发告警
        assert len(alerts) == 0

    def test_check_result_multiple_rules(
        self,
        db: Session,
        sample_result: InspectionResult,
    ):
        """测试多个告警规则"""
        # 创建多个规则
        rule1 = AlertRule(
            name="CPU告警",
            resource_type="host",
            metric_name="cpu_usage",
            operator=">",
            threshold=80.0,
            level="warning",
            enabled=True,
        )
        rule2 = AlertRule(
            name="磁盘告警",
            resource_type="host",
            metric_name="disk_usage",
            operator=">",
            threshold=85.0,
            level="critical",
            enabled=True,
        )
        db.add_all([rule1, rule2])
        db.commit()

        engine = AlertEngine()
        alerts = engine.check_result(db, sample_result)

        assert len(alerts) == 2
        levels = [alert.level for alert in alerts]
        assert "warning" in levels
        assert "critical" in levels

    def test_check_result_resource_type_mismatch(
        self,
        db: Session,
        sample_result: InspectionResult,
    ):
        """测试资源类型不匹配"""
        # 创建一个不同资源类型的规则
        rule = AlertRule(
            name="数据库CPU告警",
            resource_type="database",
            metric_name="cpu_usage",
            operator=">",
            threshold=80.0,
            level="critical",
            enabled=True,
        )
        db.add(rule)
        db.commit()

        engine = AlertEngine()
        alerts = engine.check_result(db, sample_result)

        # 资源类型不匹配，不应触发告警
        assert len(alerts) == 0

    def test_check_result_no_resource_type_filter(
        self,
        db: Session,
        sample_result: InspectionResult,
    ):
        """测试规则无资源类型过滤（匹配所有）"""
        # 创建一个没有指定资源类型的规则
        rule = AlertRule(
            name="通用CPU告警",
            resource_type=None,  # 不限制资源类型
            metric_name="cpu_usage",
            operator=">",
            threshold=80.0,
            level="warning",
            enabled=True,
        )
        db.add(rule)
        db.commit()

        engine = AlertEngine()
        alerts = engine.check_result(db, sample_result)

        assert len(alerts) == 1

    def test_check_result_empty_metrics(
        self,
        db: Session,
        sample_task: InspectionTask,
        sample_resource: Resource,
    ):
        """测试空指标列表"""
        result = InspectionResult(
            task_id=sample_task.id,
            resource_id=sample_resource.id,
            status="normal",
            metrics=[],
        )
        db.add(result)
        db.commit()

        # 创建规则
        rule = AlertRule(
            name="CPU告警",
            resource_type="host",
            metric_name="cpu_usage",
            operator=">",
            threshold=80.0,
            level="warning",
            enabled=True,
        )
        db.add(rule)
        db.commit()

        engine = AlertEngine()
        alerts = engine.check_result(db, result)

        assert len(alerts) == 0

    def test_check_result_none_metrics(
        self,
        db: Session,
        sample_task: InspectionTask,
        sample_resource: Resource,
    ):
        """测试 None 指标"""
        result = InspectionResult(
            task_id=sample_task.id,
            resource_id=sample_resource.id,
            status="normal",
            metrics=None,
        )
        db.add(result)
        db.commit()

        # 创建规则
        rule = AlertRule(
            name="CPU告警",
            resource_type="host",
            metric_name="cpu_usage",
            operator=">",
            threshold=80.0,
            level="warning",
            enabled=True,
        )
        db.add(rule)
        db.commit()

        engine = AlertEngine()
        alerts = engine.check_result(db, result)

        assert len(alerts) == 0

    def test_check_result_no_rules(
        self,
        db: Session,
        sample_result: InspectionResult,
    ):
        """测试没有告警规则"""
        engine = AlertEngine()
        alerts = engine.check_result(db, sample_result)

        assert len(alerts) == 0


class TestCreateAlert:
    """测试创建告警"""

    def test_create_alert_content(
        self,
        db: Session,
        sample_result: InspectionResult,
        sample_alert_rule: AlertRule,
    ):
        """测试告警内容格式"""
        engine = AlertEngine()
        alerts = engine.check_result(db, sample_result)

        assert len(alerts) == 1
        alert = alerts[0]

        # 验证告警内容包含关键信息
        assert "test-server" in alert.content  # 资源名称
        assert "cpu_usage" in alert.content  # 指标名称
        assert "85" in alert.content  # 指标值
        assert "%" in alert.content  # 单位
        assert "80" in alert.content  # 阈值

    def test_alert_saved_to_database(
        self,
        db: Session,
        sample_result: InspectionResult,
        sample_alert_rule: AlertRule,
    ):
        """测试告警保存到数据库"""
        engine = AlertEngine()
        alerts = engine.check_result(db, sample_result)

        # 从数据库重新查询
        saved_alerts = db.query(Alert).filter(Alert.result_id == sample_result.id).all()

        assert len(saved_alerts) == 1
        assert saved_alerts[0].id is not None
        assert saved_alerts[0].content == alerts[0].content


class TestGetResourceType:
    """测试获取资源类型"""

    def test_get_resource_type(
        self,
        db: Session,
        sample_resource: Resource,
    ):
        """测试获取资源类型"""
        engine = AlertEngine()
        resource_type = engine._get_resource_type(db, sample_resource.id)

        assert resource_type == "host"

    def test_get_resource_type_not_found(self, db: Session):
        """测试资源不存在"""
        engine = AlertEngine()
        resource_type = engine._get_resource_type(db, 9999)

        assert resource_type is None


class TestGetResourceName:
    """测试获取资源名称"""

    def test_get_resource_name_with_relation(
        self,
        db: Session,
        sample_result: InspectionResult,
    ):
        """测试通过关联获取资源名称"""
        engine = AlertEngine()
        name = engine._get_resource_name(sample_result)

        assert name == "test-server"

    def test_get_resource_name_without_relation(
        self,
        db: Session,
        sample_task: InspectionTask,
    ):
        """测试没有关联时的资源名称"""
        # 创建一个没有关联 resource 的结果（模拟）
        result = Mock()
        result.resource = None
        result.resource_id = 123
        # 配置 getattr 返回 None
        result.resource_name = None

        engine = AlertEngine()
        name = engine._get_resource_name(result)

        assert name == "资源#123"


class TestCompareStr:
    """测试字符串比较"""

    def test_string_equal(self):
        """测试字符串相等"""
        engine = AlertEngine()
        assert engine._compare_str("error", "==", "error") is True
        assert engine._compare_str("error", "==", "ok") is False

    def test_string_not_equal(self):
        """测试字符串不相等"""
        engine = AlertEngine()
        assert engine._compare_str("error", "!=", "ok") is True
        assert engine._compare_str("error", "!=", "error") is False

    def test_string_unsupported_operators(self):
        """测试字符串不支持的操作符"""
        engine = AlertEngine()
        # 字符串不支持数值比较操作符
        assert engine._compare_str("abc", ">", "def") is False
        assert engine._compare_str("abc", "<", "def") is False
        assert engine._compare_str("abc", ">=", "def") is False
        assert engine._compare_str("abc", "<=", "def") is False