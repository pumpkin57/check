"""
报告 API 测试
"""

import pytest
from datetime import date
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, SyncSessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    """每个测试前设置数据库"""
    Base.metadata.drop_all(bind=SyncSessionLocal().bind)
    Base.metadata.create_all(bind=SyncSessionLocal().bind)

    # 创建基础数据
    client.post("/api/systems/", json={"name": "系统A"})
    client.post("/api/systems/environments/", json={"name": "生产", "system_id": 1})
    client.post("/api/resources/", json={
        "name": "服务器",
        "type": "host",
        "system_id": 1,
        "environment_id": 1
    })


def test_generate_report_success():
    """测试成功生成报告"""
    # 先创建巡检任务和执行巡检以产生结果
    client.post("/api/inspections/tasks/", json={
        "name": "主机巡检",
        "resource_id": 1,
        "inspection_type": "host",
        "schedule": "0 2 * * *"
    })

    # 生成报告
    response = client.post("/api/reports/generate", json={
        "date": str(date.today())
    })

    assert response.status_code == 201
    data = response.json()
    assert "title" in data
    assert "summary" in data
    assert data["date"] == str(date.today())


def test_generate_report_duplicate():
    """测试重复生成报告"""
    # 先生成一个报告
    client.post("/api/reports/generate", json={"date": str(date.today())})

    # 再次生成相同日期的报告应失败
    response = client.post("/api/reports/generate", json={"date": str(date.today())})

    assert response.status_code == 400
    assert "已存在" in response.json()["detail"]


def test_generate_report_with_filters():
    """测试带过滤条件生成报告"""
    response = client.post("/api/reports/generate", json={
        "system_id": 1,
        "environment_id": 1,
        "date": str(date.today())
    })

    assert response.status_code == 201
    data = response.json()
    assert data["system_id"] == 1
    assert data["environment_id"] == 1


def test_list_reports():
    """测试列出报告"""
    # 先生成报告
    client.post("/api/reports/generate", json={"date": str(date.today())})

    # 列出报告
    response = client.get("/api/reports/")

    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_list_reports_with_filters():
    """测试带过滤条件列出报告"""
    # 先生成报告
    client.post("/api/reports/generate", json={
        "system_id": 1,
        "date": str(date.today())
    })

    # 按系统过滤
    response = client.get("/api/reports/", params={"system_id": 1})

    assert response.status_code == 200
    for report in response.json():
        assert report["system_id"] == 1


def test_list_reports_by_date():
    """测试按日期列出报告"""
    # 先生成报告
    client.post("/api/reports/generate", json={"date": str(date.today())})

    # 按日期过滤
    response = client.get("/api/reports/", params={"date": str(date.today())})

    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_get_report_detail():
    """测试获取报告详情"""
    # 先生成报告
    gen_response = client.post("/api/reports/generate", json={"date": str(date.today())})
    report_id = gen_response.json()["id"]

    # 获取详情
    response = client.get(f"/api/reports/{report_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == report_id
    assert "summary" in data
    assert "content" in data


def test_get_report_not_found():
    """测试获取不存在的报告"""
    response = client.get("/api/reports/9999")

    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


def test_delete_report():
    """测试删除报告"""
    # 先生成报告
    gen_response = client.post("/api/reports/generate", json={"date": str(date.today())})
    report_id = gen_response.json()["id"]

    # 删除报告
    response = client.delete(f"/api/reports/{report_id}")

    assert response.status_code == 204

    # 验证已删除
    get_response = client.get(f"/api/reports/{report_id}")
    assert get_response.status_code == 404


def test_delete_report_not_found():
    """测试删除不存在的报告"""
    response = client.delete("/api/reports/9999")

    assert response.status_code == 404


def test_report_pagination():
    """测试报告分页"""
    # 生成多个报告（不同日期）
    client.post("/api/reports/generate", json={"date": str(date.today())})

    # 测试分页参数
    response = client.get("/api/reports/", params={"skip": 0, "limit": 10})

    assert response.status_code == 200
    assert len(response.json()) <= 10