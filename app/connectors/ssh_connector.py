# app/connectors/ssh_connector.py
import logging
import paramiko
from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class SSHConnector(BaseConnector):
    """SSH 连接器"""

    def __init__(self, host: str, port: int = 22, credentials: dict = None, timeout: int = 30):
        super().__init__(host, port, credentials or {}, timeout)
        self._client = None

    def connect(self) -> bool:
        """建立 SSH 连接"""
        try:
            self._client = paramiko.SSHClient()
            self._client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            self._client.connect(
                hostname=self.host,
                port=self.port,
                username=self.credentials.get("username", "root"),
                password=self.credentials.get("password"),
                key_filename=self.credentials.get("key_file"),
                timeout=self.timeout
            )
            return True
        except Exception as e:
            logger.error(f"SSH连接失败 {self.host}:{self.port}: {e}")
            return False

    def execute(self, command: str) -> tuple[int, str, str]:
        """
        执行命令

        Returns:
            (exit_code, stdout, stderr)
        """
        if not self.is_connected():
            raise ConnectionError("SSH未连接")

        stdin, stdout, stderr = self._client.exec_command(command, timeout=self.timeout)
        return (
            stdout.channel.recv_exit_status(),
            stdout.read().decode('utf-8'),
            stderr.read().decode('utf-8')
        )

    def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None

    def is_connected(self) -> bool:
        return self._client is not None and self._client.get_transport() is not None