import pytest
from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_app_root():
    """测试应用根路径"""
    response = client.get("/")
    assert response.status_code == 200


def test_app_health():
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_openapi_docs():
    """测试API文档可用"""
    response = client.get("/docs")
    assert response.status_code == 200