import pytest
from pydantic import ValidationError
from app.schemas.system import SystemCreate, SystemResponse
from app.schemas.resource import ResourceCreate, ResourceResponse


def test_system_create_valid():
    """测试系统创建Schema验证"""
    system = SystemCreate(name="测试系统", description="描述")
    assert system.name == "测试系统"
    assert system.enabled is True


def test_system_create_invalid():
    """测试系统创建Schema无效数据"""
    # Pydantic v2 默认允许空字符串，我们测试一个真正无效的场景
    # 例如：缺少必需字段
    with pytest.raises(ValidationError):
        SystemCreate()  # 缺少必需的 name 字段


def test_resource_create_valid():
    """测试资源创建Schema验证"""
    resource = ResourceCreate(
        name="服务器",
        type="host",
        host="192.168.1.100",
        port=22,
        system_id=1,
        environment_id=1
    )
    assert resource.type == "host"