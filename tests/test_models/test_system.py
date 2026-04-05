import pytest
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import Base, SyncSessionLocal
from app.models.system import System, Environment


@pytest.fixture
def db():
    """测试数据库会话"""
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    session = SyncSessionLocal()
    yield session
    session.close()


def test_create_system(db: Session):
    """测试创建系统"""
    system = System(
        name="测试系统",
        description="这是一个测试系统"
    )
    db.add(system)
    db.commit()
    db.refresh(system)

    assert system.id is not None
    assert system.name == "测试系统"
    assert system.enabled is True
    assert system.created_at is not None


def test_create_environment(db: Session):
    """测试创建环境"""
    system = System(name="测试系统")
    db.add(system)
    db.commit()

    environment = Environment(
        name="生产环境",
        description="生产部署环境",
        system_id=system.id
    )
    db.add(environment)
    db.commit()
    db.refresh(environment)

    assert environment.id is not None
    assert environment.system_id == system.id
    assert environment.enabled is True


def test_system_environment_relationship(db: Session):
    """测试系统和环境的关系"""
    system = System(name="系统A")
    db.add(system)
    db.commit()

    env1 = Environment(name="开发", system_id=system.id)
    env2 = Environment(name="生产", system_id=system.id)
    db.add_all([env1, env2])
    db.commit()

    db.refresh(system)
    assert len(system.environments) == 2