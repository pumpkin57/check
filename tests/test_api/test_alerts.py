import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, SyncSessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    """每个测试前重置数据库"""
    Base.metadata.drop_all(bind=SyncSessionLocal().bind)
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    # 创建测试数据：系统和资源
    client.post("/api/systems/", json={"name": "系统A"})
    client.post("/api/systems/environments/", json={"name": "生产", "system_id": 1})
    client.post("/api/resources/", json={"name": "服务器", "type": "host", "system_id": 1, "environment_id": 1})


# ============== 规则管理测试 ==============

def test_create_alert_rule():
    """测试创建告警规则"""
    response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "CPU使用率告警",
            "resource_type": "host",
            "metric_name": "cpu_usage",
            "operator": ">",
            "threshold": 80.0,
            "level": "warning",
            "enabled": True
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "CPU使用率告警"
    assert data["metric_name"] == "cpu_usage"
    assert data["operator"] == ">"
    assert data["threshold"] == 80.0
    assert data["level"] == "warning"
    assert data["enabled"] is True
    assert "id" in data
    assert "created_at" in data


def test_create_alert_rule_with_invalid_operator():
    """测试创建告警规则时使用无效的运算符"""
    response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "CPU使用率告警",
            "resource_type": "host",
            "metric_name": "cpu_usage",
            "operator": "invalid",  # 无效运算符
            "threshold": 80.0,
            "level": "warning"
        }
    )
    assert response.status_code == 422  # Validation error


def test_create_alert_rule_with_invalid_level():
    """测试创建告警规则时使用无效的级别"""
    response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "CPU使用率告警",
            "resource_type": "host",
            "metric_name": "cpu_usage",
            "operator": ">",
            "threshold": 80.0,
            "level": "invalid"  # 无效级别
        }
    )
    assert response.status_code == 422  # Validation error


def test_create_alert_rule_with_all_operators():
    """测试创建告警规则时使用所有支持的运算符"""
    operators = [">", "<", ">=", "<=", "==", "!="]
    for op in operators:
        response = client.post(
            "/api/alerts/rules/",
            json={
                "name": f"规则_{op}",
                "metric_name": "test_metric",
                "operator": op,
                "threshold": 50.0,
                "level": "warning"
            }
        )
        assert response.status_code == 201, f"Operator {op} should be valid"
        assert response.json()["operator"] == op


def test_list_alert_rules():
    """测试列出告警规则"""
    # 创建多条规则
    for i in range(3):
        client.post(
            "/api/alerts/rules/",
            json={
                "name": f"规则{i}",
                "metric_name": f"metric_{i}",
                "operator": ">",
                "threshold": 50.0,
                "level": "warning" if i % 2 == 0 else "critical"
            }
        )

    response = client.get("/api/alerts/rules/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 3


def test_list_alert_rules_with_pagination():
    """测试分页列出告警规则"""
    # 创建多条规则
    for i in range(5):
        client.post(
            "/api/alerts/rules/",
            json={
                "name": f"分页规则{i}",
                "metric_name": f"metric_{i}",
                "operator": ">",
                "threshold": 50.0,
                "level": "warning"
            }
        )

    # 测试跳过
    response = client.get("/api/alerts/rules/?skip=2&limit=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_get_alert_rule():
    """测试获取单个告警规则"""
    # 创建规则
    create_response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "磁盘告警",
            "resource_type": "host",
            "metric_name": "disk_usage",
            "operator": ">=",
            "threshold": 90.0,
            "level": "critical",
            "enabled": True
        }
    )
    rule_id = create_response.json()["id"]

    # 获取规则
    response = client.get(f"/api/alerts/rules/{rule_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == rule_id
    assert data["name"] == "磁盘告警"
    assert data["metric_name"] == "disk_usage"
    assert data["operator"] == ">="
    assert data["threshold"] == 90.0
    assert data["level"] == "critical"


def test_get_alert_rule_not_found():
    """测试获取不存在的告警规则"""
    response = client.get("/api/alerts/rules/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "告警规则不存在"


def test_update_alert_rule_full():
    """测试完整更新告警规则（PUT）"""
    # 创建规则
    create_response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "原始规则",
            "metric_name": "original_metric",
            "operator": ">",
            "threshold": 50.0,
            "level": "warning"
        }
    )
    rule_id = create_response.json()["id"]

    # 完整更新
    response = client.put(
        f"/api/alerts/rules/{rule_id}",
        json={
            "name": "更新后规则",
            "resource_type": "mysql",
            "metric_name": "updated_metric",
            "operator": "<",
            "threshold": 30.0,
            "level": "critical",
            "enabled": False
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "更新后规则"
    assert data["resource_type"] == "mysql"
    assert data["metric_name"] == "updated_metric"
    assert data["operator"] == "<"
    assert data["threshold"] == 30.0
    assert data["level"] == "critical"
    assert data["enabled"] is False


def test_update_alert_rule_not_found():
    """测试更新不存在的告警规则"""
    response = client.put(
        "/api/alerts/rules/9999",
        json={
            "name": "测试",
            "metric_name": "test",
            "operator": ">",
            "threshold": 50.0,
            "level": "warning"
        }
    )
    assert response.status_code == 404


def test_patch_alert_rule_partial():
    """测试部分更新告警规则（PATCH）"""
    # 创建规则
    create_response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "原始规则",
            "metric_name": "test_metric",
            "operator": ">",
            "threshold": 50.0,
            "level": "warning",
            "enabled": True
        }
    )
    rule_id = create_response.json()["id"]

    # 部分更新：只更新 enabled
    response = client.patch(
        f"/api/alerts/rules/{rule_id}",
        json={"enabled": False}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["enabled"] is False
    assert data["name"] == "原始规则"  # 其他字段保持不变

    # 部分更新：只更新 threshold
    response = client.patch(
        f"/api/alerts/rules/{rule_id}",
        json={"threshold": 99.9}
    )
    assert response.status_code == 200
    assert response.json()["threshold"] == 99.9


def test_patch_alert_rule_with_invalid_operator():
    """测试部分更新时使用无效运算符"""
    # 创建规则
    create_response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "测试规则",
            "metric_name": "test",
            "operator": ">",
            "threshold": 50.0,
            "level": "warning"
        }
    )
    rule_id = create_response.json()["id"]

    # 尝试用无效运算符更新
    response = client.patch(
        f"/api/alerts/rules/{rule_id}",
        json={"operator": "invalid"}
    )
    assert response.status_code == 422


def test_delete_alert_rule():
    """测试删除告警规则"""
    # 创建规则
    create_response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "待删除规则",
            "metric_name": "test",
            "operator": ">",
            "threshold": 50.0,
            "level": "warning"
        }
    )
    rule_id = create_response.json()["id"]

    # 删除规则
    response = client.delete(f"/api/alerts/rules/{rule_id}")
    assert response.status_code == 200
    assert response.json()["message"] == "告警规则已删除"

    # 验证已删除
    get_response = client.get(f"/api/alerts/rules/{rule_id}")
    assert get_response.status_code == 404


def test_delete_alert_rule_not_found():
    """测试删除不存在的告警规则"""
    response = client.delete("/api/alerts/rules/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "告警规则不存在"


# ============== 告警记录测试 ==============

def test_list_alerts_empty():
    """测试空告警记录列表"""
    response = client.get("/api/alerts/")
    assert response.status_code == 200
    assert response.json() == []


def test_list_alerts_with_filter():
    """测试带过滤条件列出告警记录"""
    # 首先创建巡检任务和结果
    task_response = client.post(
        "/api/inspections/tasks/",
        json={
            "name": "测试任务",
            "resource_id": 1,
            "inspection_type": "host"
        }
    )

    # 直接创建告警记录
    from app.database import SyncSessionLocal
    from app.models.alert import Alert
    from app.models.inspection import InspectionResult

    db = SyncSessionLocal()
    # 创建巡检结果
    result = InspectionResult(
        task_id=1,
        resource_id=1,
        status="normal",
        metrics=[]
    )
    db.add(result)
    db.commit()
    db.refresh(result)

    # 创建告警记录
    alert1 = Alert(result_id=result.id, level="warning", content="CPU使用率过高")
    alert2 = Alert(result_id=result.id, level="critical", content="磁盘空间不足")
    db.add_all([alert1, alert2])
    db.commit()
    db.close()

    # 测试无过滤
    response = client.get("/api/alerts/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2

    # 测试按级别过滤
    response = client.get("/api/alerts/?level=warning")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["level"] == "warning"

    response = client.get("/api/alerts/?level=critical")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["level"] == "critical"

    # 测试按结果ID过滤
    response = client.get(f"/api/alerts/?result_id={result.id}")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_get_alert():
    """测试获取单个告警记录"""
    from app.database import SyncSessionLocal
    from app.models.alert import Alert
    from app.models.inspection import InspectionResult

    db = SyncSessionLocal()
    # 创建巡检结果
    result = InspectionResult(
        task_id=1,
        resource_id=1,
        status="normal",
        metrics=[]
    )
    db.add(result)
    db.commit()
    db.refresh(result)

    # 创建告警记录
    alert = Alert(result_id=result.id, level="critical", content="内存不足")
    db.add(alert)
    db.commit()
    db.refresh(alert)
    alert_id = alert.id
    db.close()

    response = client.get(f"/api/alerts/{alert_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == alert_id
    assert data["level"] == "critical"
    assert data["content"] == "内存不足"


def test_get_alert_not_found():
    """测试获取不存在的告警记录"""
    response = client.get("/api/alerts/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "告警记录不存在"


def test_alert_rules_with_optional_resource_type():
    """测试创建不带资源类型的告警规则"""
    response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "通用规则",
            "metric_name": "response_time",
            "operator": ">",
            "threshold": 1000.0,
            "level": "warning"
            # 不指定 resource_type
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["resource_type"] is None


def test_alert_rules_default_enabled():
    """测试告警规则默认启用"""
    response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "测试规则",
            "metric_name": "test_metric",
            "operator": ">",
            "threshold": 50.0,
            "level": "warning"
            # 不指定 enabled
        }
    )
    assert response.status_code == 201
    assert response.json()["enabled"] is True


def test_alert_rules_disabled():
    """测试创建禁用的告警规则"""
    response = client.post(
        "/api/alerts/rules/",
        json={
            "name": "禁用规则",
            "metric_name": "test_metric",
            "operator": ">",
            "threshold": 50.0,
            "level": "warning",
            "enabled": False
        }
    )
    assert response.status_code == 201
    assert response.json()["enabled"] is False