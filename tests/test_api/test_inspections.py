import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, SyncSessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=SyncSessionLocal().bind)
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    # 创建测试数据
    client.post("/api/systems/", json={"name": "系统A"})
    client.post("/api/systems/environments/", json={"name": "生产", "system_id": 1})
    client.post("/api/resources/", json={"name": "服务器", "type": "host", "system_id": 1, "environment_id": 1})


def test_create_inspection_task():
    """测试创建巡检任务"""
    response = client.post(
        "/api/inspections/tasks/",
        json={
            "name": "主机巡检",
            "resource_id": 1,
            "inspection_type": "host",
            "schedule": "0 2 * * *"
        }
    )
    assert response.status_code == 200
    assert response.json()["inspection_type"] == "host"


def test_list_inspection_tasks():
    """测试列出巡检任务"""
    client.post("/api/inspections/tasks/", json={"name": "任务1", "resource_id": 1, "inspection_type": "host"})
    response = client.get("/api/inspections/tasks/")
    assert response.status_code == 200
    assert len(response.json()) >= 1