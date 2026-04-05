import pytest
from sqlalchemy.orm import Session
from app.database import Base, SyncSessionLocal
from app.models.alert import AlertRule, Alert
from app.models.inspection import InspectionTask, InspectionResult
from app.models.resource import Resource
from app.models.system import System, Environment


@pytest.fixture
def db():
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    session = SyncSessionLocal()
    yield session
    session.close()


@pytest.fixture
def sample_result(db: Session):
    system = System(name="系统A")
    db.add(system)
    db.commit()
    env = Environment(name="生产", system_id=system.id)
    db.add(env)
    db.commit()
    resource = Resource(name="服务器", type="host", system_id=system.id, environment_id=env.id)
    db.add(resource)
    db.commit()
    task = InspectionTask(name="巡检", resource_id=resource.id, inspection_type="host")
    db.add(task)
    db.commit()
    result = InspectionResult(task_id=task.id, resource_id=resource.id, status="warning")
    db.add(result)
    db.commit()
    return result


def test_create_alert_rule(db: Session):
    """测试创建告警规则"""
    rule = AlertRule(
        name="CPU使用率告警",
        resource_type="host",
        metric_name="cpu_usage",
        operator=">",
        threshold=80.0,
        level="warning"
    )
    db.add(rule)
    db.commit()

    assert rule.id is not None
    assert rule.operator == ">"


def test_create_alert(db: Session, sample_result):
    """测试创建告警记录"""
    alert = Alert(
        result_id=sample_result.id,
        level="warning",
        content="CPU使用率超过80%"
    )
    db.add(alert)
    db.commit()

    assert alert.level == "warning"