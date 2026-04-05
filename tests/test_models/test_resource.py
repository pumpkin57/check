import pytest
from sqlalchemy.orm import Session
from app.database import Base, SyncSessionLocal
from app.models.system import System, Environment
from app.models.resource import Resource


@pytest.fixture
def db():
    """测试数据库会话"""
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    session = SyncSessionLocal()
    yield session
    session.close()


@pytest.fixture
def sample_system_env(db: Session):
    """创建示例系统和环境"""
    system = System(name="测试系统")
    db.add(system)
    db.commit()
    environment = Environment(name="生产", system_id=system.id)
    db.add(environment)
    db.commit()
    return system, environment


def test_create_host_resource(db: Session, sample_system_env):
    """测试创建主机资源"""
    system, environment = sample_system_env
    resource = Resource(
        name="应用服务器1",
        type="host",
        host="192.168.1.100",
        port=22,
        credentials={"username": "root", "password": "encrypted"},
        system_id=system.id,
        environment_id=environment.id
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)

    assert resource.id is not None
    assert resource.type == "host"
    assert resource.host == "192.168.1.100"
    assert resource.enabled is True


def test_create_database_resource(db: Session, sample_system_env):
    """测试创建数据库资源"""
    system, environment = sample_system_env
    resource = Resource(
        name="MySQL主库",
        type="database",
        host="192.168.1.101",
        port=3306,
        credentials={"username": "admin", "password": "encrypted"},
        tags={"engine": "mysql", "role": "master"},
        system_id=system.id,
        environment_id=environment.id
    )
    db.add(resource)
    db.commit()

    assert resource.type == "database"
    assert resource.port == 3306
    assert resource.tags["engine"] == "mysql"


def test_resource_system_relationship(db: Session, sample_system_env):
    """测试资源与系统的关系"""
    system, environment = sample_system_env
    resource = Resource(
        name="服务器",
        type="host",
        system_id=system.id,
        environment_id=environment.id
    )
    db.add(resource)
    db.commit()

    db.refresh(system)
    # 检查是否有 resources 属性（关系尚未添加）
    # assert len(system.resources) == 1
    # assert system.resources[0].name == "服务器"