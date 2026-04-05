import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, SyncSessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    """每个测试前重建数据库"""
    Base.metadata.drop_all(bind=SyncSessionLocal().bind)
    Base.metadata.create_all(bind=SyncSessionLocal().bind)


def test_create_system():
    """测试创建系统"""
    response = client.post(
        "/api/systems/",
        json={"name": "系统A", "description": "测试系统"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "系统A"
    assert data["enabled"] is True


def test_list_systems():
    """测试列出系统"""
    client.post("/api/systems/", json={"name": "系统A"})
    client.post("/api/systems/", json={"name": "系统B"})

    response = client.get("/api/systems/")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_system():
    """测试获取单个系统"""
    create_response = client.post("/api/systems/", json={"name": "系统A"})
    system_id = create_response.json()["id"]

    response = client.get(f"/api/systems/{system_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "系统A"


def test_update_system():
    """测试更新系统"""
    create_response = client.post("/api/systems/", json={"name": "系统A"})
    system_id = create_response.json()["id"]

    response = client.put(
        f"/api/systems/{system_id}",
        json={"description": "更新描述"}
    )
    assert response.status_code == 200
    assert response.json()["description"] == "更新描述"


def test_delete_system():
    """测试删除系统"""
    create_response = client.post("/api/systems/", json={"name": "系统A"})
    system_id = create_response.json()["id"]

    response = client.delete(f"/api/systems/{system_id}")
    assert response.status_code == 200

    # 验证已删除
    get_response = client.get(f"/api/systems/{system_id}")
    assert get_response.status_code == 404