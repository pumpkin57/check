import pytest
from app.connectors.base import BaseConnector


def test_base_connector_is_abstract():
    """测试连接器基类是抽象类"""
    with pytest.raises(TypeError):
        BaseConnector(host="localhost", port=22, credentials={})


def test_base_connector_subclass():
    """测试连接器子类实现"""
    class TestConnector(BaseConnector):
        def connect(self) -> bool:
            return True

        def close(self) -> None:
            pass

        def is_connected(self) -> bool:
            return True

    connector = TestConnector(host="localhost", port=22, credentials={"user": "test"}, timeout=60)
    assert connector.host == "localhost"
    assert connector.port == 22
    assert connector.credentials == {"user": "test"}
    assert connector.timeout == 60


def test_connector_context_manager():
    """测试连接器上下文管理器"""
    class TestConnector(BaseConnector):
        def __init__(self, host, port, credentials, timeout=30):
            super().__init__(host, port, credentials, timeout)
            self.connected = False

        def connect(self) -> bool:
            self.connected = True
            return True

        def close(self) -> None:
            self.connected = False

        def is_connected(self) -> bool:
            return self.connected

    with TestConnector("localhost", 22, {}) as connector:
        assert connector.connected is True

    assert connector.connected is False