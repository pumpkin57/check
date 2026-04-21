import pytest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, SyncSessionLocal
from app.plugins.base import InspectionResult, Metric, MetricStatus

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


def test_execute_inspection_task_not_found():
    """测试执行不存在的任务"""
    response = client.post("/api/inspections/execute/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "任务不存在"


def test_execute_inspection_with_real_engine():
    """测试使用真实巡检引擎执行巡检"""
    # 创建巡检任务
    task_response = client.post(
        "/api/inspections/tasks/",
        json={
            "name": "主机巡检",
            "resource_id": 1,
            "inspection_type": "host",
            "schedule": "0 2 * * *"
        }
    )
    assert task_response.status_code == 200
    task_id = task_response.json()["id"]

    # 创建 mock 巡检结果
    mock_result = InspectionResult(
        resource_id=1,
        resource_name="服务器",
        resource_type="host",
        status=MetricStatus.NORMAL,
        metrics=[
            Metric(name="cpu_usage", value=45.5, unit="%", status=MetricStatus.NORMAL, message="CPU使用率正常"),
            Metric(name="memory_usage", value=72.3, unit="%", status=MetricStatus.WARNING, message="内存使用率较高")
        ],
        message="巡检完成",
        duration=1500
    )

    # Mock inspector
    with patch('app.api.inspections.get_inspector') as mock_get_inspector:
        mock_inspector = Mock()
        mock_inspector.inspect_resource.return_value = mock_result
        mock_get_inspector.return_value = mock_inspector

        # 执行巡检
        response = client.post(f"/api/inspections/execute/{task_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "巡检已执行"
        assert data["status"] == "normal"
        assert data["metrics_count"] == 2
        assert "result_id" in data

        # 验证 inspector 被正确调用
        mock_inspector.inspect_resource.assert_called_once()


def test_execute_inspection_saves_result_with_metrics():
    """测试巡检结果正确保存指标数据"""
    # 创建巡检任务
    task_response = client.post(
        "/api/inspections/tasks/",
        json={
            "name": "数据库巡检",
            "resource_id": 1,
            "inspection_type": "host"
        }
    )
    task_id = task_response.json()["id"]

    # 创建 mock 巡检结果（包含多种状态）
    mock_result = InspectionResult(
        resource_id=1,
        resource_name="服务器",
        resource_type="host",
        status=MetricStatus.CRITICAL,
        metrics=[
            Metric(name="disk_usage", value=95.0, unit="%", status=MetricStatus.CRITICAL, threshold={"max": 90}, message="磁盘空间不足"),
        ],
        message="发现严重问题",
        duration=800
    )

    with patch('app.api.inspections.get_inspector') as mock_get_inspector:
        mock_inspector = Mock()
        mock_inspector.inspect_resource.return_value = mock_result
        mock_get_inspector.return_value = mock_inspector

        # 执行巡检
        response = client.post(f"/api/inspections/execute/{task_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "critical"
        assert data["metrics_count"] == 1

    # 验证结果已保存到数据库
    results_response = client.get("/api/inspections/results/")
    results = results_response.json()
    assert len(results) >= 1

    # 验证最新结果
    latest_result = results[-1]
    assert latest_result["status"] == "critical"
    assert latest_result["message"] == "发现严重问题"
    assert len(latest_result["metrics"]) == 1
    assert latest_result["metrics"][0]["name"] == "disk_usage"
    assert latest_result["metrics"][0]["status"] == "critical"


def test_execute_inspection_resource_not_found():
    """测试资源不存在时的错误处理"""
    # 创建一个关联不存在资源的任务
    from app.database import SyncSessionLocal
    from app.models.inspection import InspectionTask

    db = SyncSessionLocal()
    task = InspectionTask(name="孤立任务", resource_id=9999, inspection_type="host")
    db.add(task)
    db.commit()
    db.refresh(task)
    task_id = task.id
    db.close()

    # 尝试执行巡检
    response = client.post(f"/api/inspections/execute/{task_id}")
    assert response.status_code == 404
    assert response.json()["detail"] == "资源不存在"


def test_patch_task_partial_update():
    """测试部分更新任务"""
    # 创建任务
    task_response = client.post(
        "/api/inspections/tasks/",
        json={
            "name": "测试任务",
            "resource_id": 1,
            "inspection_type": "host",
            "schedule": "0 2 * * *",
            "enabled": True
        }
    )
    task_id = task_response.json()["id"]

    # 部分更新：禁用任务
    response = client.patch(
        f"/api/inspections/tasks/{task_id}",
        json={"enabled": False}
    )
    assert response.status_code == 200
    assert response.json()["enabled"] is False

    # 部分更新：修改调度
    response = client.patch(
        f"/api/inspections/tasks/{task_id}",
        json={"schedule": "0 3 * * *"}
    )
    assert response.status_code == 200
    assert response.json()["schedule"] == "0 3 * * *"


def test_put_task_full_update():
    """测试完整更新任务"""
    # 创建任务
    task_response = client.post(
        "/api/inspections/tasks/",
        json={
            "name": "原始任务",
            "resource_id": 1,
            "inspection_type": "host",
            "schedule": "0 2 * * *",
            "enabled": True
        }
    )
    task_id = task_response.json()["id"]

    # 完整更新
    response = client.put(
        f"/api/inspections/tasks/{task_id}",
        json={
            "name": "更新后的任务",
            "resource_id": 1,
            "inspection_type": "mysql",
            "schedule": "0 4 * * *",
            "enabled": False
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "更新后的任务"
    assert data["inspection_type"] == "mysql"
    assert data["schedule"] == "0 4 * * *"
    assert data["enabled"] is False


def test_create_task_with_scheduler():
    """测试创建任务时集成调度器"""
    with patch('app.api.inspections.get_scheduler') as mock_get_scheduler:
        mock_scheduler = Mock()
        mock_get_scheduler.return_value = mock_scheduler

        # 创建启用且有调度的任务
        response = client.post(
            "/api/inspections/tasks/",
            json={
                "name": "调度任务",
                "resource_id": 1,
                "inspection_type": "host",
                "schedule": "0 2 * * *",
                "enabled": True
            }
        )
        assert response.status_code == 200
        # 验证调度器被调用
        mock_scheduler.add_job.assert_called_once()

        # 重置 mock
        mock_scheduler.reset_mock()

        # 创建禁用的任务，不应添加到调度器
        response = client.post(
            "/api/inspections/tasks/",
            json={
                "name": "禁用任务",
                "resource_id": 1,
                "inspection_type": "host",
                "schedule": "0 2 * * *",
                "enabled": False
            }
        )
        assert response.status_code == 200
        mock_scheduler.add_job.assert_not_called()


def test_delete_task_removes_from_scheduler():
    """测试删除任务时从调度器移除"""
    with patch('app.api.inspections.get_scheduler') as mock_get_scheduler:
        mock_scheduler = Mock()
        mock_get_scheduler.return_value = mock_scheduler

        # 创建任务
        task_response = client.post(
            "/api/inspections/tasks/",
            json={
                "name": "待删除任务",
                "resource_id": 1,
                "inspection_type": "host",
                "schedule": "0 2 * * *"
            }
        )
        task_id = task_response.json()["id"]

        # 删除任务
        response = client.delete(f"/api/inspections/tasks/{task_id}")
        assert response.status_code == 200
        # 验证调度器移除任务被调用
        mock_scheduler.remove_job.assert_called_once_with(f"inspection_task_{task_id}")


def test_patch_task_reschedule():
    """测试部分更新时重新调度"""
    with patch('app.api.inspections.get_scheduler') as mock_get_scheduler:
        mock_scheduler = Mock()
        mock_get_scheduler.return_value = mock_scheduler

        # 创建任务
        task_response = client.post(
            "/api/inspections/tasks/",
            json={
                "name": "测试任务",
                "resource_id": 1,
                "inspection_type": "host",
                "schedule": "0 2 * * *",
                "enabled": True
            }
        )
        task_id = task_response.json()["id"]

        # 重置 mock
        mock_scheduler.reset_mock()

        # 更新 enabled 字段，应触发重新调度
        response = client.patch(
            f"/api/inspections/tasks/{task_id}",
            json={"enabled": False}
        )
        assert response.status_code == 200
        mock_scheduler.update_job.assert_called_once()