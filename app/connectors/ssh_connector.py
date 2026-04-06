# app/connectors/ssh_connector.py
import logging
import paramiko
from pathlib import Path
from typing import Any
from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class SSHConnector(BaseConnector):
    """SSH 连接器"""

    def __init__(
        self,
        host: str,
        port: int = 22,
        credentials: dict | None = None,
        timeout: int = 30,
        known_hosts_file: str | Path | None = None
    ):
        super().__init__(host, port, credentials or {}, timeout)
        self._client: paramiko.SSHClient | None = None
        self._known_hosts_file = Path(known_hosts_file) if known_hosts_file else None

    def connect(self) -> bool:
        """建立 SSH 连接"""
        try:
            self._client = paramiko.SSHClient()

            # 安全策略：优先使用 known_hosts 文件验证，否则使用 WarningPolicy
            if self._known_hosts_file and self._known_hosts_file.exists():
                self._client.load_host_keys(str(self._known_hosts_file))
                # 对于已知主机，使用严格策略
                self._client.set_missing_host_key_policy(paramiko.RejectPolicy())
                logger.debug(f"使用 known_hosts 文件验证: {self._known_hosts_file}")
            else:
                # 没有提供 known_hosts 文件时，使用 WarningPolicy 警告而非自动接受
                self._client.set_missing_host_key_policy(paramiko.WarningPolicy())
                logger.warning(
                    f"未提供 known_hosts 文件，使用 WarningPolicy。"
                    f"建议设置 known_hosts_file 参数以提高安全性。"
                )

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
            stdout.read().decode('utf-8', errors='replace'),
            stderr.read().decode('utf-8', errors='replace')
        )

    def close(self) -> None:
        """关闭连接并清理资源"""
        if self._client:
            try:
                self._client.close()
            except Exception as e:
                logger.warning(f"关闭 SSH 连接时发生错误: {e}")
            finally:
                self._client = None

    def is_connected(self) -> bool:
        """检查是否已连接"""
        if self._client is None:
            return False
        try:
            transport = self._client.get_transport()
            return transport is not None and transport.is_active()
        except Exception:
            return False