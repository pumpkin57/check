# tests/test_connectors/test_ssh_connector.py
import pytest
from unittest.mock import Mock, patch, MagicMock
from app.connectors.ssh_connector import SSHConnector


def test_ssh_connector_initialization():
    """测试 SSH 连接器初始化"""
    connector = SSHConnector(
        host="192.168.1.100",
        port=22,
        credentials={"username": "root", "password": "test123"}
    )
    assert connector.host == "192.168.1.100"
    assert connector.port == 22
    assert connector._client is None


def test_ssh_connector_default_port():
    """测试默认端口"""
    connector = SSHConnector(host="localhost", credentials={})
    assert connector.port == 22


def test_ssh_connector_is_connected_false_initially():
    """测试初始状态未连接"""
    connector = SSHConnector(host="localhost", credentials={})
    assert connector.is_connected() is False


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_connect_success(mock_ssh_client_class):
    """测试连接成功"""
    mock_client = MagicMock()
    mock_ssh_client_class.return_value = mock_client

    connector = SSHConnector(host="localhost", credentials={"username": "root", "password": "test"})
    result = connector.connect()

    assert result is True
    mock_client.connect.assert_called_once()


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_connect_failure(mock_ssh_client_class):
    """测试连接失败"""
    mock_client = MagicMock()
    mock_client.connect.side_effect = Exception("Connection refused")
    mock_ssh_client_class.return_value = mock_client

    connector = SSHConnector(host="localhost", credentials={})
    result = connector.connect()

    assert result is False


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_execute(mock_ssh_client_class):
    """测试执行命令"""
    mock_client = MagicMock()
    mock_stdout = MagicMock()
    mock_stdout.channel.recv_exit_status.return_value = 0
    mock_stdout.read.return_value = b"test output\n"

    mock_stderr = MagicMock()
    mock_stderr.read.return_value = b""

    mock_client.exec_command.return_value = (None, mock_stdout, mock_stderr)
    mock_ssh_client_class.return_value = mock_client

    connector = SSHConnector(host="localhost", credentials={})
    connector.connect()

    exit_code, stdout, stderr = connector.execute("ls -la")

    assert exit_code == 0
    assert stdout == "test output\n"
    assert stderr == ""


def test_ssh_connector_execute_not_connected():
    """测试未连接时执行命令抛出异常"""
    connector = SSHConnector(host="localhost", credentials={})

    with pytest.raises(ConnectionError, match="SSH未连接"):
        connector.execute("ls")