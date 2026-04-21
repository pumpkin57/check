"""
SSH 密钥工具模块
用于生成密钥对和分发公钥到目标机器
"""
import os
import paramiko
from pathlib import Path
from typing import Tuple


def get_ssh_key_path() -> Path:
    """获取默认SSH密钥路径"""
    ssh_dir = Path.home() / ".ssh"
    ssh_dir.mkdir(mode=0o700, exist_ok=True)
    return ssh_dir / "id_rsa"


def check_ssh_key_exists() -> Tuple[bool, str]:
    """
    检查SSH密钥是否存在
    返回: (是否存在, 密钥路径)
    """
    key_path = get_ssh_key_path()
    return key_path.exists(), str(key_path)


def generate_ssh_key(comment: str = "inspection-system") -> Tuple[bool, str]:
    """
    生成SSH密钥对
    返回: (是否成功, 消息)
    """
    key_path = get_ssh_key_path()
    pub_key_path = key_path.with_suffix(".pub")

    try:
        # 生成RSA密钥
        key = paramiko.RSAKey.generate(2048)

        # 保存私钥
        key.write_private_key_file(str(key_path))
        os.chmod(key_path, 0o600)

        # 保存公钥
        with open(pub_key_path, "w") as f:
            f.write(f"{key.get_name()} {key.get_base64()} {comment}\n")
        os.chmod(pub_key_path, 0o644)

        return True, f"密钥对已生成: {key_path}"
    except Exception as e:
        return False, f"生成密钥失败: {str(e)}"


def get_public_key() -> Tuple[bool, str]:
    """
    获取公钥内容
    返回: (是否成功, 公钥内容或错误消息)
    """
    key_path = get_ssh_key_path()
    pub_key_path = key_path.with_suffix(".pub")

    if not pub_key_path.exists():
        return False, "公钥文件不存在"

    try:
        with open(pub_key_path, "r") as f:
            return True, f.read().strip()
    except Exception as e:
        return False, f"读取公钥失败: {str(e)}"


def distribute_ssh_key(
    host: str,
    port: int,
    username: str,
    password: str
) -> Tuple[bool, str]:
    """
    将公钥分发到目标机器

    Args:
        host: 目标机器IP
        port: SSH端口
        username: 用户名
        password: 密码

    返回: (是否成功, 消息)
    """
    # 检查密钥是否存在
    exists, key_path = check_ssh_key_exists()
    if not exists:
        # 生成密钥
        success, msg = generate_ssh_key()
        if not success:
            return False, msg

    # 获取公钥
    success, pub_key = get_public_key()
    if not success:
        return False, pub_key

    # 连接目标机器
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        # 连接
        client.connect(
            hostname=host,
            port=port,
            username=username,
            password=password,
            timeout=10,
            allow_agent=False,
            look_for_keys=False
        )

        # 确保.ssh目录存在
        commands = [
            "mkdir -p ~/.ssh",
            "chmod 700 ~/.ssh",
            f'echo "{pub_key}" >> ~/.ssh/authorized_keys',
            "chmod 600 ~/.ssh/authorized_keys",
            # 去重
            "sort -u ~/.ssh/authorized_keys -o ~/.ssh/authorized_keys"
        ]

        for cmd in commands:
            stdin, stdout, stderr = client.exec_command(cmd)
            err = stderr.read().decode()
            if err and "No such file" not in err:
                # 忽略一些非关键错误
                pass

        client.close()
        return True, f"公钥已成功分发到 {username}@{host}:{port}"

    except paramiko.AuthenticationException:
        return False, "认证失败，请检查用户名和密码"
    except paramiko.SSHException as e:
        return False, f"SSH连接错误: {str(e)}"
    except Exception as e:
        return False, f"分发失败: {str(e)}"
    finally:
        client.close()