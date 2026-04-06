# app/connectors/base.py
from abc import ABC, abstractmethod


class BaseConnector(ABC):
    """连接器基类"""

    def __init__(self, host: str, port: int, credentials: dict, timeout: int = 30):
        self.host = host
        self.port = port
        self.credentials = credentials
        self.timeout = timeout

    @abstractmethod
    def connect(self) -> bool:
        """建立连接"""
        pass

    @abstractmethod
    def close(self) -> None:
        """关闭连接"""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """检查连接状态"""
        pass

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()