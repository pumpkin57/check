# tests/test_connectors/test_ssh_connector.py
import pytest
import paramiko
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


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_close(mock_ssh_client_class):
    """测试关闭连接"""
    mock_client = MagicMock()
    mock_transport = MagicMock()
    mock_transport.is_active.return_value = True
    mock_client.get_transport.return_value = mock_transport
    mock_ssh_client_class.return_value = mock_client

    connector = SSHConnector(host="localhost", credentials={"username": "root", "password": "test"})
    connector.connect()
    assert connector.is_connected() is True

    connector.close()

    mock_client.close.assert_called_once()
    assert connector.is_connected() is False
    assert connector._client is None


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_is_connected_after_connect(mock_ssh_client_class):
    """测试连接后 is_connected 返回 True"""
    mock_client = MagicMock()
    mock_transport = MagicMock()
    mock_transport.is_active.return_value = True
    mock_client.get_transport.return_value = mock_transport
    mock_ssh_client_class.return_value = mock_client

    connector = SSHConnector(host="localhost", credentials={})
    connector.connect()

    assert connector.is_connected() is True
    mock_transport.is_active.assert_called()


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_is_connected_transport_inactive(mock_ssh_client_class):
    """测试传输层不活跃时 is_connected 返回 False"""
    mock_client = MagicMock()
    mock_transport = MagicMock()
    mock_transport.is_active.return_value = False
    mock_client.get_transport.return_value = mock_transport
    mock_ssh_client_class.return_value = mock_client

    connector = SSHConnector(host="localhost", credentials={})
    connector.connect()

    assert connector.is_connected() is False


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_close_handles_exception(mock_ssh_client_class):
    """测试关闭连接时异常处理"""
    mock_client = MagicMock()
    mock_client.close.side_effect = Exception("Close error")
    mock_ssh_client_class.return_value = mock_client

    connector = SSHConnector(host="localhost", credentials={})
    connector.connect()

    # 应该不抛出异常，正常完成
    connector.close()

    assert connector._client is None


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_with_known_hosts_file(mock_ssh_client_class, tmp_path):
    """测试使用 known_hosts 文件"""
    mock_client = MagicMock()
    mock_ssh_client_class.return_value = mock_client

    # 创建临时的 known_hosts 文件
    known_hosts = tmp_path / "known_hosts"
    known_hosts.write_text("example.com ssh-rsa AAAAB3NzaC1yc2E...\n")

    connector = SSHConnector(
        host="localhost",
        credentials={"username": "root", "password": "test"},
        known_hosts_file=known_hosts
    )
    result = connector.connect()

    assert result is True
    mock_client.load_host_keys.assert_called_once_with(str(known_hosts))
    # 应该使用 RejectPolicy（严格策略）- 检查 set_missing_host_key_policy 是否被调用
    mock_client.set_missing_host_key_policy.assert_called_once()
    # 验证传入的是 RejectPolicy 实例
    policy_arg = mock_client.set_missing_host_key_policy.call_args[0][0]
    assert isinstance(policy_arg, paramiko.RejectPolicy)


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_without_known_hosts_uses_warning_policy(mock_ssh_client_class):
    """测试未提供 known_hosts 文件时使用 WarningPolicy"""
    mock_client = MagicMock()
    mock_ssh_client_class.return_value = mock_client

    connector = SSHConnector(host="localhost", credentials={"username": "root", "password": "test"})
    result = connector.connect()

    assert result is True
    # 应该使用 WarningPolicy - 检查 set_missing_host_key_policy 是否被调用
    mock_client.set_missing_host_key_policy.assert_called_once()
    # 验证传入的是 WarningPolicy 实例
    policy_arg = mock_client.set_missing_host_key_policy.call_args[0][0]
    assert isinstance(policy_arg, paramiko.WarningPolicy)


def test_ssh_connector_context_manager():
    """测试上下文管理器协议"""
    with patch('app.connectors.ssh_connector.paramiko.SSHClient') as mock_ssh_client_class:
        mock_client = MagicMock()
        mock_transport = MagicMock()
        mock_transport.is_active.return_value = True
        mock_client.get_transport.return_value = mock_transport
        mock_ssh_client_class.return_value = mock_client

        with SSHConnector(host="localhost", credentials={}) as connector:
            assert connector.is_connected() is True

        # 退出上下文后应该关闭连接
        mock_client.close.assert_called_once()


@patch('app.connectors.ssh_connector.paramiko.SSHClient')
def test_ssh_connector_decode_with_errors(mock_ssh_client_class):
    """测试解码异常处理（errors='replace'）"""
    mock_client = MagicMock()
    mock_stdout = MagicMock()
    mock_stdout.channel.recv_exit_status.return_value = 0
    # 无效 UTF-8 字节序列
    mock_stdout.read.return_value = b"test \xff\xfe output\n"

    mock_stderr = MagicMock()
    mock_stderr.read.return_value = b"\xff\xfe"

    mock_client.exec_command.return_value = (None, mock_stdout, mock_stderr)
    mock_ssh_client_class.return_value = mock_client

    connector = SSHConnector(host="localhost", credentials={})
    connector.connect()

    exit_code, stdout, stderr = connector.execute("ls")

    assert exit_code == 0
    # 应该包含替换字符，而不是抛出异常
    assert "test" in stdout
    assert len(stderr) >= 0  # 不应该抛出异常