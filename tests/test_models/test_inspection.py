import pytest
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import Base, SyncSessionLocal
from app.models.system import System, Environment
from app.models.resource import Resource
from app.models.inspection import InspectionTask, InspectionResult, InspectionItem, Report


@pytest.fixture
def db():
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    session = SyncSessionLocal()
    yield session
    session.close()


@pytest.fixture
def sample_resource(db: Session):
    system = System(name="系统A")
    db.add(system)
    db.commit()
    env = Environment(name="生产", system_id=system.id)
    db.add(env)
    db.commit()
    resource = Resource(
        name="服务器",
        type="host",
        host="192.168.1.100",
        system_id=system.id,
        environment_id=env.id
    )
    db.add(resource)
    db.commit()
    return resource


def test_create_inspection_task(db: Session, sample_resource):
    """测试创建巡检任务"""
    task = InspectionTask(
        name="主机巡检",
        resource_id=sample_resource.id,
        inspection_type="host",
        schedule="0 2 * * *"
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    assert task.id is not None
    assert task.enabled is True
    assert task.schedule == "0 2 * * *"


def test_create_inspection_result(db: Session, sample_resource):
    """测试创建巡检结果"""
    task = InspectionTask(
        name="主机巡检",
        resource_id=sample_resource.id,
        inspection_type="host"
    )
    db.add(task)
    db.commit()

    result = InspectionResult(
        task_id=task.id,
        resource_id=sample_resource.id,
        status="normal",
        metrics={"cpu_usage": 45.5, "memory_usage": 60.2},
        message="巡检正常",
        duration=1500
    )
    db.add(result)
    db.commit()

    assert result.status == "normal"
    assert result.metrics["cpu_usage"] == 45.5


def test_create_report(db: Session, sample_resource):
    """测试创建报告"""
    system = db.query(System).first()
    env = db.query(Environment).first()

    report = Report(
        title="日报",
        system_id=system.id,
        environment_id=env.id,
        date=datetime.now().date(),
        summary={"critical": 0, "warning": 2},
        content={"resources": []}
    )
    db.add(report)
    db.commit()

    assert report.title == "日报"