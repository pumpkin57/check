"""伙伴接口 API 测试"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestIntegrationsAPI:
    """伙伴接口 API 测试类"""

    def test_create_integration(self):
        """测试创建伙伴接口"""
        response = client.post("/api/integrations/", json={
            "name": "测试监控系统",
            "type": "monitor",
            "base_url": "https://monitor.example.com",
            "auth_type": "token",
            "auth_config": {"token": "test_token"},
            "timeout": 30,
            "enabled": True
        })
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "测试监控系统"
        assert data["type"] == "monitor"
        assert "id" in data

    def test_list_integrations(self):
        """测试获取伙伴接口列表"""
        response = client.get("/api/integrations/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_integration(self):
        """测试获取单个伙伴接口"""
        # 先创建一个
        create_response = client.post("/api/integrations/", json={
            "name": "获取测试接口",
            "type": "api",
            "base_url": "https://api.example.com",
            "enabled": True
        })
        integration_id = create_response.json()["id"]

        # 再获取
        response = client.get(f"/api/integrations/{integration_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == integration_id
        assert data["name"] == "获取测试接口"

    def test_update_integration(self):
        """测试更新伙伴接口"""
        # 先创建一个
        create_response = client.post("/api/integrations/", json={
            "name": "更新测试接口",
            "type": "custom",
            "base_url": "https://custom.example.com",
            "enabled": True
        })
        integration_id = create_response.json()["id"]

        # 再更新
        response = client.put(f"/api/integrations/{integration_id}", json={
            "name": "更新后的接口",
            "timeout": 60
        })
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "更新后的接口"
        assert data["timeout"] == 60

    def test_delete_integration(self):
        """测试删除伙伴接口"""
        # 先创建一个
        create_response = client.post("/api/integrations/", json={
            "name": "待删除接口",
            "type": "api",
            "base_url": "https://delete.example.com",
            "enabled": True
        })
        integration_id = create_response.json()["id"]

        # 再删除
        response = client.delete(f"/api/integrations/{integration_id}")
        assert response.status_code == 200
        assert response.json()["message"] == "接口已删除"

        # 验证已删除
        get_response = client.get(f"/api/integrations/{integration_id}")
        assert get_response.status_code == 404

    def test_test_integration_connection(self):
        """测试连接测试功能"""
        # 创建一个接口
        create_response = client.post("/api/integrations/", json={
            "name": "连接测试接口",
            "type": "monitor",
            "base_url": "https://httpbin.org/status/200",  # 使用 httpbin 测试
            "auth_type": "none",
            "timeout": 10,
            "enabled": True
        })
        integration_id = create_response.json()["id"]

        # 测试连接
        response = client.post(f"/api/integrations/{integration_id}/test")
        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert "message" in data