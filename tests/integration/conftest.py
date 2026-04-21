"""
集成测试 Fixtures

提供测试所需的 SSH 容器、数据库会话等 fixtures。
"""

import pytest
import time
import os
from testcontainers.core.container import DockerContainer
from testcontainers.core.waiting_utils import wait_for_logs

from app.database import Base, SyncSessionLocal, sync_engine


@pytest.fixture(scope="module")
def ssh_container():
    """
    启动 SSH 容器用于测试

    使用 linuxserver/openssh-server 镜像
    返回容器连接信息
    """
    # 检查 Docker 是否可用
    try:
        import docker as docker_module
        client = docker_module.from_env()
        client.ping()
    except Exception as e:
        pytest.skip(f"Docker not available: {e}")

    container = DockerContainer("linuxserver/openssh-server:latest")
    container.with_env("PASSWORD_ACCESS", "true")
    container.with_env("USER_PASSWORD", "testpass")
    container.with_env("USER_NAME", "testuser")
    container.with_env("SUDO_ACCESS", "true")  # 允许 sudo 执行命令
    container.with_exposed_ports(2222)

    container.start()

    # 等待 SSH 服务就绪
    time.sleep(10)  # 给容器足够的启动时间

    try:
        wait_for_logs(container, "sshd", timeout=30)
    except Exception:
        pass  # 继续尝试

    # 获取容器信息
    host = container.get_container_host_ip()
    port = container.get_exposed_port(2222)

    # 如果 host 是 0.0.0.0，改为 localhost
    if host == "0.0.0.0" or host == "":
        host = "localhost"

    yield {
        "host": host,
        "port": int(port),
        "username": "testuser",
        "password": "testpass"
    }

    # 清理容器
    container.stop()


@pytest.fixture
def db_session():
    """创建测试数据库会话"""
    # 创建所有表
    Base.metadata.create_all(bind=sync_engine)

    db = SyncSessionLocal()

    yield db

    # 清理
    db.close()
    Base.metadata.drop_all(bind=sync_engine)


@pytest.fixture
def sample_system(db_session):
    """创建测试系统"""
    from app.models.system import System

    system = System(name="测试系统", description="集成测试系统")
    db_session.add(system)
    db_session.commit()
    db_session.refresh(system)
    return system


@pytest.fixture
def sample_environment(db_session, sample_system):
    """创建测试环境"""
    from app.models.system import Environment

    env = Environment(name="测试环境", system_id=sample_system.id)
    db_session.add(env)
    db_session.commit()
    db_session.refresh(env)
    return env


@pytest.fixture
def sample_resource(db_session, sample_system, sample_environment):
    """创建测试资源"""
    from app.models.resource import Resource

    resource = Resource(
        name="测试服务器",
        type="host",
        host="localhost",
        port=22,
        system_id=sample_system.id,
        environment_id=sample_environment.id,
        credentials={"username": "testuser", "password": "testpass"}
    )
    db_session.add(resource)
    db_session.commit()
    db_session.refresh(resource)
    return resource


@pytest.fixture
def ssh_resource(db_session, sample_system, sample_environment, ssh_container):
    """创建 SSH 测试资源（使用容器信息）"""
    from app.models.resource import Resource

    resource = Resource(
        name="SSH测试服务器",
        type="host",
        host=ssh_container["host"],
        port=ssh_container["port"],
        system_id=sample_system.id,
        environment_id=sample_environment.id,
        credentials={
            "username": ssh_container["username"],
            "password": ssh_container["password"]
        }
    )
    db_session.add(resource)
    db_session.commit()
    db_session.refresh(resource)
    return resource


@pytest.fixture
def sample_task(db_session, sample_resource):
    """创建测试巡检任务"""
    from app.models.inspection import InspectionTask

    task = InspectionTask(
        name="测试巡检任务",
        resource_id=sample_resource.id,
        inspection_type="host",
        schedule="*/5 * * * *",
        enabled=True
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)
    return task


@pytest.fixture
def sample_alert_rule(db_session):
    """创建测试告警规则"""
    from app.models.alert import AlertRule

    rule = AlertRule(
        name="CPU使用率告警",
        resource_type="host",
        metric_name="cpu_usage",
        operator=">",
        threshold=90.0,
        level="warning",
        enabled=True
    )
    db_session.add(rule)
    db_session.commit()
    db_session.refresh(rule)
    return rule