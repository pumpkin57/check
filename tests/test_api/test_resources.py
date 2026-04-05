import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, SyncSessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=SyncSessionLocal().bind)
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    # 创建测试用的系统和环境
    client.post("/api/systems/", json={"name": "系统A"})
    client.post("/api/systems/environments/", json={"name": "生产", "system_id": 1})


def test_create_host_resource():
    """测试创建主机资源"""
    response = client.post(
        "/api/resources/",
        json={
            "name": "应用服务器",
            "type": "host",
            "host": "192.168.1.100",
            "port": 22,
            "system_id": 1,
            "environment_id": 1
        }
    )
    assert response.status_code == 200
    assert response.json()["type"] == "host"


def test_list_resources():
    """测试列出资源"""
    client.post("/api/resources/", json={"name": "服务器1", "type": "host", "system_id": 1, "environment_id": 1})
    client.post("/api/resources/", json={"name": "服务器2", "type": "host", "system_id": 1, "environment_id": 1})

    response = client.get("/api/resources/")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_filter_resources_by_type():
    """测试按类型筛选资源"""
    client.post("/api/resources/", json={"name": "主机", "type": "host", "system_id": 1, "environment_id": 1})
    client.post("/api/resources/", json={"name": "数据库", "type": "database", "system_id": 1, "environment_id": 1})

    response = client.get("/api/resources/?type=host")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["type"] == "host"