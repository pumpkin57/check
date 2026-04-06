# 插件系统实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现可扩展的巡检插件系统，支持多种资源类型的巡检，包括插件基类、连接器层、插件管理器、巡检引擎和三个内置插件。

**Architecture:** 分层架构 — Inspector 协调任务执行，PluginManager 管理插件生命周期，InspectionPlugin 定义插件接口，Connectors 提供统一连接能力。

**Tech Stack:** Python 3.12, paramiko (SSH), pymysql (MySQL), redis (Redis client), pytest (测试)

---

## File Structure

```
app/
├── core/
│   ├── __init__.py
│   └── inspector.py              # 巡检引擎
├── connectors/
│   ├── __init__.py
│   ├── base.py                   # 连接器基类
│   └── ssh_connector.py          # SSH 连接器
├── plugins/
│   ├── __init__.py
│   ├── base.py                   # 插件基类 + Metric + InspectionResult
│   ├── manager.py                # 插件管理器
│   └── builtin/
│       ├── __init__.py
│       └── host/
│           ├── __init__.py
│           └── system.py         # 主机系统巡检插件

tests/
├── test_connectors/
│   ├── __init__.py
│   └── test_ssh_connector.py
├── test_plugins/
│   ├── __init__.py
│   ├── test_base.py
│   ├── test_manager.py
│   └── test_host_system.py
└── test_core/
    ├── __init__.py
    └── test_inspector.py
```

---

## Phase 1: 基础设施

### Task 1: 插件基类和数据结构

**Files:**
- Create: `app/plugins/__init__.py`
- Create: `app/plugins/base.py`
- Test: `tests/test_plugins/__init__.py`
- Test: `tests/test_plugins/test_base.py`

- [ ] **Step 1: 创建测试目录和文件**

```bash
mkdir -p tests/test_plugins tests/test_connectors tests/test_core
touch tests/test_plugins/__init__.py tests/test_connectors/__init__.py tests/test_core/__init__.py
```

- [ ] **Step 2: 编写插件基类测试**

创建 `tests/test_plugins/test_base.py`:

```python
import pytest
from app.plugins.base import MetricStatus, Metric, InspectionResult, InspectionPlugin


def test_metric_status_values():
    """测试指标状态枚举值"""
    assert MetricStatus.NORMAL == "normal"
    assert MetricStatus.WARNING == "warning"
    assert MetricStatus.CRITICAL == "critical"


def test_metric_creation():
    """测试指标创建"""
    metric = Metric(
        name="cpu_usage",
        value=75.5,
        unit="%",
        status=MetricStatus.WARNING,
        threshold={"warning": 80, "critical": 90},
        message="CPU使用率 75.5%"
    )
    assert metric.name == "cpu_usage"
    assert metric.value == 75.5
    assert metric.unit == "%"
    assert metric.status == MetricStatus.WARNING


def test_metric_default_values():
    """测试指标默认值"""
    metric = Metric(name="test", value=100)
    assert metric.unit == ""
    assert metric.status == MetricStatus.NORMAL
    assert metric.threshold is None
    assert metric.message == ""


def test_inspection_result_creation():
    """测试巡检结果创建"""
    result = InspectionResult(
        resource_id=1,
        resource_name="server1",
        resource_type="host",
        status=MetricStatus.NORMAL,
        metrics=[Metric(name="cpu", value=50)]
    )
    assert result.resource_id == 1
    assert result.status == MetricStatus.NORMAL
    assert len(result.metrics) == 1
    assert result.message == ""
    assert result.duration == 0


def test_inspection_plugin_is_abstract():
    """测试插件基类是抽象类"""
    with pytest.raises(TypeError):
        InspectionPlugin()


def test_inspection_plugin_subclass():
    """测试插件子类实现"""
    class TestPlugin(InspectionPlugin):
        name = "test_plugin"
        version = "1.0.0"
        resource_type = "test"
        
        def check(self, resource, connectors):
            return InspectionResult(
                resource_id=resource["id"],
                resource_name=resource["name"],
                resource_type=resource["type"],
                status=MetricStatus.NORMAL,
                metrics=[]
            )
    
    plugin = TestPlugin()
    assert plugin.name == "test_plugin"
    assert plugin.version == "1.0.0"
    assert plugin.resource_type == "test"
    
    # 测试 get_metric_definitions 默认实现
    assert plugin.get_metric_definitions() == []
    
    # 测试 validate_config 默认实现
    assert plugin.validate_config({}) is True
```

- [ ] **Step 3: 运行测试验证失败**

运行: `source venv/bin/activate && python -m pytest tests/test_plugins/test_base.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 4: 创建插件包初始化**

创建 `app/plugins/__init__.py`:

```python
"""巡检插件包"""

from app.plugins.base import (
    MetricStatus,
    Metric,
    InspectionResult,
    InspectionPlugin
)

__all__ = [
    "MetricStatus",
    "Metric",
    "InspectionResult",
    "InspectionPlugin"
]
```

- [ ] **Step 5: 创建插件基类**

创建 `app/plugins/base.py`:

```python
"""插件基类和数据结构"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional
from enum import Enum


class MetricStatus(str, Enum):
    """指标状态"""
    NORMAL = "normal"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class Metric:
    """标准化指标"""
    name: str                    # 指标名称，如 cpu_usage
    value: Any                   # 指标值
    unit: str = ""               # 单位，如 %, MB, 个
    status: MetricStatus = MetricStatus.NORMAL
    threshold: Optional[dict] = None  # 阈值配置
    message: str = ""            # 补充说明


@dataclass
class InspectionResult:
    """巡检结果"""
    resource_id: int
    resource_name: str
    resource_type: str
    status: MetricStatus         # 整体状态
    metrics: list[Metric] = field(default_factory=list)  # 指标列表
    message: str = ""
    duration: int = 0            # 执行耗时(ms)


class InspectionPlugin(ABC):
    """插件基类"""
    
    # 插件元信息（子类必须覆盖）
    name: str = ""               # 插件名称
    version: str = "1.0.0"       # 版本号
    resource_type: str = ""      # 适用资源类型
    
    @abstractmethod
    def check(self, resource: dict, connectors: dict) -> InspectionResult:
        """
        执行巡检
        
        Args:
            resource: 资源配置信息
            connectors: 可用的连接器实例
        
        Returns:
            巡检结果
        """
        pass
    
    def get_metric_definitions(self) -> list[dict]:
        """
        返回该插件采集的指标定义列表
        
        Returns:
            [{"name": "cpu_usage", "description": "CPU使用率", "unit": "%", "default_threshold": {...}}]
        """
        return []
    
    def validate_config(self, resource: dict) -> bool:
        """验证资源配置是否有效"""
        return True
```

- [ ] **Step 6: 运行测试验证通过**

运行: `source venv/bin/activate && python -m pytest tests/test_plugins/test_base.py -v`
预期: PASS

- [ ] **Step 7: 提交**

```bash
git add app/plugins/ tests/test_plugins/
git commit -m "feat: 添加插件基类和数据结构"
```

---

### Task 2: 连接器基类

**Files:**
- Create: `app/connectors/__init__.py`
- Create: `app/connectors/base.py`
- Test: `tests/test_connectors/test_base.py`

- [ ] **Step 1: 编写连接器基类测试**

创建 `tests/test_connectors/test_base.py`:

```python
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
```

- [ ] **Step 2: 运行测试验证失败**

运行: `source venv/bin/activate && python -m pytest tests/test_connectors/test_base.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 3: 创建连接器包初始化**

创建 `app/connectors/__init__.py`:

```python
"""连接器包"""

from app.connectors.base import BaseConnector

__all__ = ["BaseConnector"]
```

- [ ] **Step 4: 创建连接器基类**

创建 `app/connectors/base.py`:

```python
"""连接器基类"""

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
```

- [ ] **Step 5: 运行测试验证通过**

运行: `source venv/bin/activate && python -m pytest tests/test_connectors/test_base.py -v`
预期: PASS

- [ ] **Step 6: 提交**

```bash
git add app/connectors/ tests/test_connectors/
git commit -m "feat: 添加连接器基类"
```

---

### Task 3: SSH 连接器

**Files:**
- Create: `app/connectors/ssh_connector.py`
- Test: `tests/test_connectors/test_ssh_connector.py`

- [ ] **Step 1: 编写 SSH 连接器测试**

创建 `tests/test_connectors/test_ssh_connector.py`:

```python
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
    assert connector.credentials["username"] == "root"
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
    
    connector = SSHConnector(
        host="localhost",
        credentials={"username": "root", "password": "test"}
    )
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
    mock_ssh_client_class.return_value = mock_client
    
    connector = SSHConnector(host="localhost", credentials={})
    connector.connect()
    connector.close()
    
    mock_client.close.assert_called_once()
    assert connector._client is None
```

- [ ] **Step 2: 运行测试验证失败**

运行: `source venv/bin/activate && python -m pytest tests/test_connectors/test_ssh_connector.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 3: 创建 SSH 连接器**

创建 `app/connectors/ssh_connector.py`:

```python
"""SSH 连接器"""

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
```

- [ ] **Step 4: 更新连接器包导出**

编辑 `app/connectors/__init__.py`:

```python
"""连接器包"""

from app.connectors.base import BaseConnector
from app.connectors.ssh_connector import SSHConnector

__all__ = ["BaseConnector", "SSHConnector"]
```

- [ ] **Step 5: 运行测试验证通过**

运行: `source venv/bin/activate && python -m pytest tests/test_connectors/test_ssh_connector.py -v`
预期: PASS

- [ ] **Step 6: 提交**

```bash
git add app/connectors/ tests/test_connectors/
git commit -m "feat: 添加 SSH 连接器"
```

---

## Phase 2: 插件管理器

### Task 4: 插件管理器

**Files:**
- Create: `app/plugins/manager.py`
- Create: `app/plugins/builtin/__init__.py`
- Create: `app/plugins/builtin/host/__init__.py`
- Test: `tests/test_plugins/test_manager.py`

- [ ] **Step 1: 创建内置插件目录结构**

```bash
mkdir -p app/plugins/builtin/host
touch app/plugins/builtin/__init__.py
touch app/plugins/builtin/host/__init__.py
```

- [ ] **Step 2: 编写插件管理器测试**

创建 `tests/test_plugins/test_manager.py`:

```python
import pytest
from app.plugins.manager import PluginManager
from app.plugins.base import InspectionPlugin, InspectionResult, MetricStatus


class MockPlugin(InspectionPlugin):
    """测试用插件"""
    name = "mock_plugin"
    version = "1.0.0"
    resource_type = "mock"
    
    def check(self, resource, connectors):
        return InspectionResult(
            resource_id=resource["id"],
            resource_name=resource["name"],
            resource_type=resource["type"],
            status=MetricStatus.NORMAL,
            metrics=[]
        )


def test_plugin_manager_initialization():
    """测试插件管理器初始化"""
    manager = PluginManager()
    assert manager._plugins == {}
    assert manager._type_mapping == {}


def test_plugin_manager_custom_dirs():
    """测试自定义插件目录"""
    manager = PluginManager(plugin_dirs=["custom/plugins"])
    assert "custom/plugins" in manager.plugin_dirs


def test_plugin_manager_get_plugin_empty():
    """测试获取不存在的插件"""
    manager = PluginManager()
    assert manager.get_plugin("nonexistent") is None


def test_plugin_manager_get_plugins_by_type_empty():
    """测试获取不存在类型的插件"""
    manager = PluginManager()
    assert manager.get_plugins_by_type("nonexistent") == []


def test_plugin_manager_list_plugins_empty():
    """测试列出空插件列表"""
    manager = PluginManager()
    assert manager.list_plugins() == []


def test_plugin_manager_reload():
    """测试重新加载插件"""
    manager = PluginManager()
    manager._plugins["test"] = MockPlugin()
    
    manager.reload()
    
    assert manager._plugins == {}
    assert manager._type_mapping == {}


def test_plugin_manager_global_instance():
    """测试全局单例"""
    from app.plugins.manager import get_plugin_manager
    
    manager1 = get_plugin_manager()
    manager2 = get_plugin_manager()
    
    assert manager1 is manager2
```

- [ ] **Step 3: 运行测试验证失败**

运行: `source venv/bin/activate && python -m pytest tests/test_plugins/test_manager.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 4: 创建插件管理器**

创建 `app/plugins/manager.py`:

```python
"""插件管理器"""

import importlib
import inspect
import logging
from pathlib import Path
from typing import Optional

from app.plugins.base import InspectionPlugin

logger = logging.getLogger(__name__)


class PluginManager:
    """插件管理器"""
    
    def __init__(self, plugin_dirs: list[str] = None):
        """
        初始化插件管理器
        
        Args:
            plugin_dirs: 插件目录列表
        """
        self.plugin_dirs = plugin_dirs or ["app/plugins/builtin"]
        self._plugins: dict[str, InspectionPlugin] = {}
        self._type_mapping: dict[str, list[str]] = {}
    
    def discover(self) -> None:
        """发现并加载所有插件"""
        for plugin_dir in self.plugin_dirs:
            self._scan_directory(Path(plugin_dir))
        logger.info(f"已加载 {len(self._plugins)} 个插件")
    
    def _scan_directory(self, directory: Path) -> None:
        """扫描目录查找插件"""
        if not directory.exists():
            logger.warning(f"插件目录不存在: {directory}")
            return
        
        for py_file in directory.rglob("*.py"):
            if py_file.name.startswith("_"):
                continue
            
            # 转换为模块路径
            module_path = str(py_file).replace("/", ".").replace("\\", ".")[:-3]
            
            try:
                self._load_plugin_from_module(module_path)
            except Exception as e:
                logger.warning(f"加载插件失败 {module_path}: {e}")
    
    def _load_plugin_from_module(self, module_path: str) -> None:
        """从模块加载插件类"""
        module = importlib.import_module(module_path)
        
        for name, obj in inspect.getmembers(module, inspect.isclass):
            # 检查是否是 InspectionPlugin 的子类（排除基类本身）
            if issubclass(obj, InspectionPlugin) and obj is not InspectionPlugin:
                # 实例化插件
                plugin = obj()
                
                if not plugin.name:
                    logger.warning(f"插件 {name} 缺少 name 属性，跳过")
                    continue
                
                # 注册插件
                self._plugins[plugin.name] = plugin
                
                # 建立类型映射
                resource_type = plugin.resource_type
                if resource_type not in self._type_mapping:
                    self._type_mapping[resource_type] = []
                self._type_mapping[resource_type].append(plugin.name)
                
                logger.debug(f"已加载插件: {plugin.name} (类型: {resource_type})")
    
    def get_plugin(self, name: str) -> Optional[InspectionPlugin]:
        """根据名称获取插件"""
        return self._plugins.get(name)
    
    def get_plugins_by_type(self, resource_type: str) -> list[InspectionPlugin]:
        """根据资源类型获取插件列表"""
        plugin_names = self._type_mapping.get(resource_type, [])
        return [self._plugins[name] for name in plugin_names]
    
    def list_plugins(self) -> list[dict]:
        """列出所有插件信息"""
        return [
            {
                "name": plugin.name,
                "version": plugin.version,
                "resource_type": plugin.resource_type
            }
            for plugin in self._plugins.values()
        ]
    
    def reload(self) -> None:
        """重新加载所有插件"""
        self._plugins.clear()
        self._type_mapping.clear()
        self.discover()


# 全局单例
_plugin_manager: Optional[PluginManager] = None


def get_plugin_manager() -> PluginManager:
    """获取全局插件管理器实例"""
    global _plugin_manager
    if _plugin_manager is None:
        _plugin_manager = PluginManager()
        _plugin_manager.discover()
    return _plugin_manager
```

- [ ] **Step 5: 更新插件包导出**

编辑 `app/plugins/__init__.py`:

```python
"""巡检插件包"""

from app.plugins.base import (
    MetricStatus,
    Metric,
    InspectionResult,
    InspectionPlugin
)
from app.plugins.manager import PluginManager, get_plugin_manager

__all__ = [
    "MetricStatus",
    "Metric",
    "InspectionResult",
    "InspectionPlugin",
    "PluginManager",
    "get_plugin_manager"
]
```

- [ ] **Step 6: 运行测试验证通过**

运行: `source venv/bin/activate && python -m pytest tests/test_plugins/test_manager.py -v`
预期: PASS

- [ ] **Step 7: 提交**

```bash
git add app/plugins/ tests/test_plugins/test_manager.py
git commit -m "feat: 添加插件管理器"
```

---

## Phase 3: 巡检引擎

### Task 5: 巡检引擎

**Files:**
- Create: `app/core/__init__.py`
- Create: `app/core/inspector.py`
- Test: `tests/test_core/__init__.py`
- Test: `tests/test_core/test_inspector.py`

- [ ] **Step 1: 创建核心模块目录**

```bash
mkdir -p app/core tests/test_core
touch app/core/__init__.py tests/test_core/__init__.py
```

- [ ] **Step 2: 编写巡检引擎测试**

创建 `tests/test_core/test_inspector.py`:

```python
import pytest
from unittest.mock import Mock, patch, MagicMock
from app.core.inspector import Inspector
from app.plugins.base import InspectionPlugin, InspectionResult, MetricStatus, Metric


class MockHostPlugin(InspectionPlugin):
    """测试用主机插件"""
    name = "mock_host"
    version = "1.0.0"
    resource_type = "host"
    
    def check(self, resource, connectors):
        return InspectionResult(
            resource_id=resource["id"],
            resource_name=resource["name"],
            resource_type=resource["type"],
            status=MetricStatus.NORMAL,
            metrics=[Metric(name="cpu_usage", value=50, unit="%")]
        )


@pytest.fixture
def mock_resource():
    """模拟资源对象"""
    resource = Mock()
    resource.id = 1
    resource.name = "test-server"
    resource.type = "host"
    resource.host = "192.168.1.100"
    resource.port = 22
    resource.credentials = {"username": "root", "password": "test"}
    resource.tags = {}
    return resource


def test_inspector_initialization():
    """测试巡检引擎初始化"""
    with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
        mock_pm = Mock()
        mock_get_pm.return_value = mock_pm
        
        inspector = Inspector(max_workers=5)
        
        assert inspector.max_workers == 5
        mock_get_pm.assert_called_once()


def test_inspect_resource_no_plugin(mock_resource):
    """测试没有找到插件的情况"""
    with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
        mock_pm = Mock()
        mock_pm.get_plugins_by_type.return_value = []
        mock_get_pm.return_value = mock_pm
        
        inspector = Inspector()
        result = inspector.inspect_resource(mock_resource)
        
        assert result.status == MetricStatus.CRITICAL
        assert "未找到适用于资源类型" in result.message


def test_inspect_resource_with_plugin(mock_resource):
    """测试使用插件巡检资源"""
    with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
        mock_pm = Mock()
        mock_plugin = MockHostPlugin()
        mock_pm.get_plugins_by_type.return_value = [mock_plugin]
        mock_get_pm.return_value = mock_pm
        
        inspector = Inspector()
        result = inspector.inspect_resource(mock_resource)
        
        assert result.resource_id == 1
        assert result.resource_name == "test-server"
        assert result.status == MetricStatus.NORMAL
        assert len(result.metrics) == 1
        assert result.metrics[0].name == "cpu_usage"


def test_inspect_resource_with_specific_plugin(mock_resource):
    """测试指定插件名称巡检"""
    with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
        mock_pm = Mock()
        mock_plugin = MockHostPlugin()
        mock_pm.get_plugin.return_value = mock_plugin
        mock_get_pm.return_value = mock_pm
        
        inspector = Inspector()
        result = inspector.inspect_resource(mock_resource, plugin_name="mock_host")
        
        mock_pm.get_plugin.assert_called_once_with("mock_host")
        assert result.status == MetricStatus.NORMAL


def test_inspect_resource_exception_handling(mock_resource):
    """测试插件执行异常处理"""
    class FailingPlugin(InspectionPlugin):
        name = "failing"
        version = "1.0.0"
        resource_type = "host"
        
        def check(self, resource, connectors):
            raise RuntimeError("Plugin error")
    
    with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
        mock_pm = Mock()
        mock_pm.get_plugins_by_type.return_value = [FailingPlugin()]
        mock_get_pm.return_value = mock_pm
        
        inspector = Inspector()
        result = inspector.inspect_resource(mock_resource)
        
        assert result.status == MetricStatus.CRITICAL
        assert "巡检执行异常" in result.message


def test_inspect_resources_concurrent(mock_resource):
    """测试并发巡检多个资源"""
    resources = [mock_resource for _ in range(3)]
    
    with patch('app.core.inspector.get_plugin_manager') as mock_get_pm:
        mock_pm = Mock()
        mock_plugin = MockHostPlugin()
        mock_pm.get_plugins_by_type.return_value = [mock_plugin]
        mock_get_pm.return_value = mock_pm
        
        inspector = Inspector(max_workers=3)
        results = inspector.inspect_resources(resources)
        
        assert len(results) == 3
        for result in results:
            assert result.status == MetricStatus.NORMAL
```

- [ ] **Step 3: 运行测试验证失败**

运行: `source venv/bin/activate && python -m pytest tests/test_core/test_inspector.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 4: 创建巡检引擎**

创建 `app/core/inspector.py`:

```python
"""巡检引擎"""

import time
import logging
from typing import Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.plugins.manager import get_plugin_manager
from app.plugins.base import InspectionResult, MetricStatus
from app.connectors.ssh_connector import SSHConnector

logger = logging.getLogger(__name__)


class Inspector:
    """巡检引擎"""
    
    def __init__(self, max_workers: int = 10):
        """
        初始化巡检引擎
        
        Args:
            max_workers: 最大并发工作线程数
        """
        self.plugin_manager = get_plugin_manager()
        self.max_workers = max_workers
    
    def inspect_resource(self, resource, plugin_name: str = None) -> InspectionResult:
        """
        巡检单个资源
        
        Args:
            resource: 资源对象
            plugin_name: 指定插件名称，不指定则使用该资源类型的默认插件
        
        Returns:
            巡检结果
        """
        start_time = time.time()
        
        # 获取插件
        if plugin_name:
            plugin = self.plugin_manager.get_plugin(plugin_name)
        else:
            plugins = self.plugin_manager.get_plugins_by_type(resource.type)
            plugin = plugins[0] if plugins else None
        
        if not plugin:
            return InspectionResult(
                resource_id=resource.id,
                resource_name=resource.name,
                resource_type=resource.type,
                status=MetricStatus.CRITICAL,
                metrics=[],
                message=f"未找到适用于资源类型 '{resource.type}' 的插件"
            )
        
        # 准备连接器
        connectors = self._create_connectors(resource)
        
        try:
            # 执行巡检
            result = plugin.check(
                resource={
                    "id": resource.id,
                    "name": resource.name,
                    "type": resource.type,
                    "host": resource.host,
                    "port": resource.port,
                    "credentials": resource.credentials or {},
                    "tags": resource.tags or {}
                },
                connectors=connectors
            )
            result.duration = int((time.time() - start_time) * 1000)
            return result
        
        except Exception as e:
            logger.error(f"巡检资源 {resource.name} 失败: {e}")
            return InspectionResult(
                resource_id=resource.id,
                resource_name=resource.name,
                resource_type=resource.type,
                status=MetricStatus.CRITICAL,
                metrics=[],
                message=f"巡检执行异常: {str(e)}",
                duration=int((time.time() - start_time) * 1000)
            )
        
        finally:
            # 关闭所有连接器
            self._close_connectors(connectors)
    
    def inspect_resources(self, resources: list) -> list[InspectionResult]:
        """
        并发巡检多个资源
        
        Args:
            resources: 资源列表
        
        Returns:
            巡检结果列表
        """
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_resource = {
                executor.submit(self.inspect_resource, resource): resource
                for resource in resources
            }
            
            # 收集结果
            for future in as_completed(future_to_resource):
                resource = future_to_resource[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"巡检资源 {resource.name} 异常: {e}")
                    results.append(InspectionResult(
                        resource_id=resource.id,
                        resource_name=resource.name,
                        resource_type=resource.type,
                        status=MetricStatus.CRITICAL,
                        metrics=[],
                        message=f"巡检异常: {str(e)}"
                    ))
        
        return results
    
    def _create_connectors(self, resource) -> dict:
        """根据资源类型创建连接器"""
        connectors = {}
        
        if resource.type in ("host", "middleware"):
            # 主机和中间件使用 SSH
            connectors["ssh"] = SSHConnector(
                host=resource.host,
                port=resource.port or 22,
                credentials=resource.credentials or {}
            )
        
        # 其他类型连接器后续添加
        
        return connectors
    
    def _close_connectors(self, connectors: dict) -> None:
        """关闭所有连接器"""
        for name, connector in connectors.items():
            try:
                connector.close()
            except Exception as e:
                logger.warning(f"关闭连接器 {name} 失败: {e}")


# 全局单例
_inspector: Optional[Inspector] = None


def get_inspector() -> Inspector:
    """获取全局巡检引擎实例"""
    global _inspector
    if _inspector is None:
        _inspector = Inspector()
    return _inspector
```

- [ ] **Step 5: 更新核心包导出**

编辑 `app/core/__init__.py`:

```python
"""核心模块"""

from app.core.inspector import Inspector, get_inspector

__all__ = ["Inspector", "get_inspector"]
```

- [ ] **Step 6: 运行测试验证通过**

运行: `source venv/bin/activate && python -m pytest tests/test_core/test_inspector.py -v`
预期: PASS

- [ ] **Step 7: 提交**

```bash
git add app/core/ tests/test_core/
git commit -m "feat: 添加巡检引擎"
```

---

## Phase 4: 内置插件

### Task 6: 主机系统巡检插件

**Files:**
- Create: `app/plugins/builtin/host/system.py`
- Test: `tests/test_plugins/test_host_system.py`

- [ ] **Step 1: 编写主机系统插件测试**

创建 `tests/test_plugins/test_host_system.py`:

```python
import pytest
from unittest.mock import Mock, patch
from app.plugins.builtin.host.system import HostSystemPlugin
from app.plugins.base import MetricStatus


@pytest.fixture
def plugin():
    """插件实例"""
    return HostSystemPlugin()


@pytest.fixture
def mock_ssh():
    """模拟 SSH 连接器"""
    ssh = Mock()
    ssh.connect.return_value = True
    ssh.is_connected.return_value = True
    return ssh


def test_plugin_metadata(plugin):
    """测试插件元数据"""
    assert plugin.name == "host_system"
    assert plugin.version == "1.0.0"
    assert plugin.resource_type == "host"


def test_get_metric_definitions(plugin):
    """测试获取指标定义"""
    definitions = plugin.get_metric_definitions()
    assert len(definitions) >= 3
    
    metric_names = [d["name"] for d in definitions]
    assert "cpu_usage" in metric_names
    assert "memory_usage" in metric_names
    assert "disk_usage" in metric_names


def test_check_cpu_usage(plugin, mock_ssh):
    """测试 CPU 使用率检查"""
    mock_ssh.execute.return_value = (0, "25.0\n", "")
    
    metric = plugin._check_cpu(mock_ssh)
    
    assert metric.name == "cpu_usage"
    assert metric.value == 75.0  # 100 - 25.0
    assert metric.unit == "%"
    assert metric.status == MetricStatus.NORMAL


def test_check_cpu_usage_warning(plugin, mock_ssh):
    """测试 CPU 使用率警告"""
    mock_ssh.execute.return_value = (0, "10.0\n", "")
    
    metric = plugin._check_cpu(mock_ssh)
    
    assert metric.value == 90.0
    assert metric.status == MetricStatus.WARNING


def test_check_memory(plugin, mock_ssh):
    """测试内存使用率检查"""
    mock_ssh.execute.return_value = (0, "Mem:          8000        6000        2000          100          500        1500", "")
    
    metric = plugin._check_memory(mock_ssh)
    
    assert metric.name == "memory_usage"
    assert metric.value == 75.0  # 6000/8000 * 100
    assert metric.unit == "%"


def test_check_no_ssh_connector(plugin):
    """测试没有 SSH 连接器"""
    resource = {"id": 1, "name": "test", "type": "host", "host": "localhost", "credentials": {}, "tags": {}}
    
    result = plugin.check(resource, {})
    
    assert result.status == MetricStatus.CRITICAL
    assert "SSH连接器不可用" in result.message


def test_check_ssh_connect_failure(plugin):
    """测试 SSH 连接失败"""
    mock_ssh = Mock()
    mock_ssh.connect.return_value = False
    
    resource = {"id": 1, "name": "test", "type": "host", "host": "localhost", "credentials": {}, "tags": {}}
    
    result = plugin.check(resource, {"ssh": mock_ssh})
    
    assert result.status == MetricStatus.CRITICAL
    assert "SSH连接失败" in result.message


def test_check_success(plugin, mock_ssh):
    """测试完整巡检成功"""
    # CPU
    mock_ssh.execute.side_effect = [
        (0, "50.0\n", ""),  # CPU idle
        (0, "Mem:          8000        4000        4000          100          500        3400", ""),  # Memory
        (0, "Filesystem      Size  Used Avail Use% Mounted on\n/dev/sda1        50G   25G   25G  50% /\n", ""),  # Disk
        (0, "0.5 0.3 0.2\n", "")  # Load
    ]
    
    resource = {"id": 1, "name": "test", "type": "host", "host": "localhost", "credentials": {}, "tags": {}}
    
    result = plugin.check(resource, {"ssh": mock_ssh})
    
    assert result.resource_id == 1
    assert result.status == MetricStatus.NORMAL
    assert len(result.metrics) >= 3
    
    mock_ssh.close.assert_called_once()
```

- [ ] **Step 2: 运行测试验证失败**

运行: `source venv/bin/activate && python -m pytest tests/test_plugins/test_host_system.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 3: 创建主机系统插件**

创建 `app/plugins/builtin/host/system.py`:

```python
"""主机系统巡检插件"""

import logging
from app.plugins.base import InspectionPlugin, InspectionResult, Metric, MetricStatus

logger = logging.getLogger(__name__)


class HostSystemPlugin(InspectionPlugin):
    """主机系统巡检插件"""
    
    name = "host_system"
    version = "1.0.0"
    resource_type = "host"
    
    # 默认阈值配置
    DEFAULT_THRESHOLDS = {
        "cpu_usage": {"warning": 80, "critical": 90},
        "memory_usage": {"warning": 85, "critical": 95},
        "disk_usage": {"warning": 85, "critical": 95},
    }
    
    def check(self, resource: dict, connectors: dict) -> InspectionResult:
        """执行主机巡检"""
        metrics = []
        
        ssh = connectors.get("ssh")
        if not ssh:
            return InspectionResult(
                resource_id=resource["id"],
                resource_name=resource["name"],
                resource_type=resource["type"],
                status=MetricStatus.CRITICAL,
                metrics=[],
                message="SSH连接器不可用"
            )
        
        # 建立 SSH 连接
        if not ssh.connect():
            return InspectionResult(
                resource_id=resource["id"],
                resource_name=resource["name"],
                resource_type=resource["type"],
                status=MetricStatus.CRITICAL,
                metrics=[],
                message="SSH连接失败"
            )
        
        try:
            # 采集 CPU 使用率
            cpu_metric = self._check_cpu(ssh)
            metrics.append(cpu_metric)
            
            # 采集内存使用率
            memory_metric = self._check_memory(ssh)
            metrics.append(memory_metric)
            
            # 采集磁盘使用率
            disk_metrics = self._check_disk(ssh)
            metrics.extend(disk_metrics)
            
            # 采集系统负载
            load_metric = self._check_load(ssh)
            metrics.append(load_metric)
            
            # 计算整体状态
            status = self._calculate_status(metrics)
            
            return InspectionResult(
                resource_id=resource["id"],
                resource_name=resource["name"],
                resource_type=resource["type"],
                status=status,
                metrics=metrics,
                message="巡检完成"
            )
        
        finally:
            ssh.close()
    
    def _check_cpu(self, ssh) -> Metric:
        """检查 CPU 使用率"""
        try:
            # 使用 top 命令获取 CPU 空闲率
            exit_code, stdout, stderr = ssh.execute(
                "top -bn1 | grep 'Cpu(s)' | awk '{print $8}' | cut -d'%' -f1"
            )
            if exit_code == 0 and stdout.strip():
                idle = float(stdout.strip())
                usage = 100 - idle
                status = self._get_status("cpu_usage", usage)
                return Metric(
                    name="cpu_usage",
                    value=round(usage, 2),
                    unit="%",
                    status=status,
                    threshold=self.DEFAULT_THRESHOLDS["cpu_usage"],
                    message=f"CPU使用率 {round(usage, 2)}%"
                )
        except Exception as e:
            logger.warning(f"获取CPU使用率失败: {e}")
        
        return Metric(name="cpu_usage", value=None, status=MetricStatus.CRITICAL, message="获取失败")
    
    def _check_memory(self, ssh) -> Metric:
        """检查内存使用率"""
        try:
            exit_code, stdout, stderr = ssh.execute("free | grep Mem")
            if exit_code == 0 and stdout.strip():
                parts = stdout.strip().split()
                total = int(parts[1])
                used = int(parts[2])
                usage = (used / total) * 100
                status = self._get_status("memory_usage", usage)
                return Metric(
                    name="memory_usage",
                    value=round(usage, 2),
                    unit="%",
                    status=status,
                    threshold=self.DEFAULT_THRESHOLDS["memory_usage"],
                    message=f"内存使用率 {round(usage, 2)}%"
                )
        except Exception as e:
            logger.warning(f"获取内存使用率失败: {e}")
        
        return Metric(name="memory_usage", value=None, status=MetricStatus.CRITICAL, message="获取失败")
    
    def _check_disk(self, ssh) -> list[Metric]:
        """检查磁盘使用率"""
        metrics = []
        try:
            exit_code, stdout, stderr = ssh.execute(
                "df -h | grep -v tmpfs | grep -v devtmpfs | tail -n +2"
            )
            if exit_code == 0:
                for line in stdout.strip().split('\n'):
                    if not line:
                        continue
                    parts = line.split()
                    if len(parts) >= 6:
                        mount = parts[5]
                        usage_str = parts[4].replace('%', '')
                        try:
                            usage = float(usage_str)
                            status = self._get_status("disk_usage", usage)
                            metrics.append(Metric(
                                name=f"disk_usage_{mount.replace('/', '_') or 'root'}",
                                value=usage,
                                unit="%",
                                status=status,
                                threshold=self.DEFAULT_THRESHOLDS["disk_usage"],
                                message=f"磁盘{mount} 使用率 {usage}%"
                            ))
                        except ValueError:
                            continue
        except Exception as e:
            logger.warning(f"获取磁盘使用率失败: {e}")
        
        return metrics
    
    def _check_load(self, ssh) -> Metric:
        """检查系统负载"""
        try:
            exit_code, stdout, stderr = ssh.execute(
                "cat /proc/loadavg | awk '{print $1, $2, $3}'"
            )
            if exit_code == 0 and stdout.strip():
                loads = stdout.strip().split()
                return Metric(
                    name="system_load",
                    value=[float(x) for x in loads],
                    unit="",
                    status=MetricStatus.NORMAL,
                    message=f"系统负载 1/5/15分钟: {'/'.join(loads)}"
                )
        except Exception as e:
            logger.warning(f"获取系统负载失败: {e}")
        
        return Metric(name="system_load", value=None, status=MetricStatus.CRITICAL, message="获取失败")
    
    def _get_status(self, metric_name: str, value: float) -> MetricStatus:
        """根据阈值判断状态"""
        threshold = self.DEFAULT_THRESHOLDS.get(metric_name, {})
        if value >= threshold.get("critical", 100):
            return MetricStatus.CRITICAL
        elif value >= threshold.get("warning", 80):
            return MetricStatus.WARNING
        return MetricStatus.NORMAL
    
    def _calculate_status(self, metrics: list[Metric]) -> MetricStatus:
        """计算整体状态"""
        for m in metrics:
            if m.status == MetricStatus.CRITICAL:
                return MetricStatus.CRITICAL
        for m in metrics:
            if m.status == MetricStatus.WARNING:
                return MetricStatus.WARNING
        return MetricStatus.NORMAL
    
    def get_metric_definitions(self) -> list[dict]:
        """返回指标定义"""
        return [
            {
                "name": "cpu_usage",
                "description": "CPU使用率",
                "unit": "%",
                "default_threshold": self.DEFAULT_THRESHOLDS["cpu_usage"]
            },
            {
                "name": "memory_usage",
                "description": "内存使用率",
                "unit": "%",
                "default_threshold": self.DEFAULT_THRESHOLDS["memory_usage"]
            },
            {
                "name": "disk_usage",
                "description": "磁盘使用率",
                "unit": "%",
                "default_threshold": self.DEFAULT_THRESHOLDS["disk_usage"]
            },
            {
                "name": "system_load",
                "description": "系统负载(1/5/15分钟)",
                "unit": ""
            }
        ]
```

- [ ] **Step 4: 运行测试验证通过**

运行: `source venv/bin/activate && python -m pytest tests/test_plugins/test_host_system.py -v`
预期: PASS

- [ ] **Step 5: 运行所有测试**

运行: `source venv/bin/activate && python -m pytest tests/ -v`
预期: PASS

- [ ] **Step 6: 提交**

```bash
git add app/plugins/builtin/host/system.py tests/test_plugins/test_host_system.py
git commit -m "feat: 添加主机系统巡检插件"
```

---

## Phase 5: 集成与API扩展

### Task 7: 集成巡检引擎到 API

**Files:**
- Modify: `app/api/inspections.py`
- Test: `tests/test_api/test_inspections.py`

- [ ] **Step 1: 更新巡检 API 测试**

编辑 `tests/test_api/test_inspections.py`，添加集成测试：

```python
# 在文件末尾添加

def test_execute_inspection_with_real_engine():
    """测试使用真实巡检引擎执行巡检"""
    # 创建系统和环境
    client.post("/api/systems/", json={"name": "系统A"})
    client.post("/api/systems/environments/", json={"name": "生产", "system_id": 1})
    
    # 创建资源
    client.post(
        "/api/resources/",
        json={
            "name": "测试服务器",
            "type": "host",
            "host": "localhost",
            "port": 22,
            "system_id": 1,
            "environment_id": 1
        }
    )
    
    # 创建巡检任务
    task_response = client.post(
        "/api/inspections/tasks/",
        json={
            "name": "主机巡检",
            "resource_id": 1,
            "inspection_type": "host",
            "schedule": "0 2 * * *"
        }
    )
    task_id = task_response.json()["id"]
    
    # 执行巡检
    execute_response = client.post(f"/api/inspections/execute/{task_id}")
    
    assert execute_response.status_code == 200
    assert "result_id" in execute_response.json()
```

- [ ] **Step 2: 更新巡检 API 使用真实引擎**

编辑 `app/api/inspections.py`，替换 `execute_inspection` 函数：

```python
from app.core.inspector import get_inspector
from app.models.resource import Resource

@router.post("/execute/{task_id}")
def execute_inspection(task_id: int, db: Session = Depends(get_db)):
    """手动执行巡检"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 获取资源
    resource = db.query(Resource).filter(Resource.id == task.resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")
    
    # 使用巡检引擎执行
    inspector = get_inspector()
    result = inspector.inspect_resource(resource)
    
    # 计算整体状态
    status = result.status.value if hasattr(result.status, 'value') else result.status
    
    # 转换指标为字典
    metrics_data = [
        {
            "name": m.name,
            "value": m.value,
            "unit": m.unit,
            "status": m.status.value if hasattr(m.status, 'value') else m.status,
            "threshold": m.threshold,
            "message": m.message
        }
        for m in result.metrics
    ]
    
    # 保存结果
    db_result = InspectionResult(
        task_id=task_id,
        resource_id=task.resource_id,
        status=status,
        metrics=metrics_data,
        message=result.message,
        duration=result.duration
    )
    db.add(db_result)
    db.commit()
    db.refresh(db_result)
    
    return {
        "message": "巡检已执行",
        "result_id": db_result.id,
        "status": status,
        "metrics_count": len(result.metrics)
    }
```

- [ ] **Step 3: 运行测试验证**

运行: `source venv/bin/activate && python -m pytest tests/test_api/test_inspections.py -v`
预期: PASS

- [ ] **Step 4: 运行所有测试**

运行: `source venv/bin/activate && python -m pytest tests/ -v`
预期: PASS

- [ ] **Step 5: 提交**

```bash
git add app/api/inspections.py tests/test_api/test_inspections.py
git commit -m "feat: 集成巡检引擎到 API"
```

---

## Phase 6: 最终验证

### Task 8: 运行完整测试套件

- [ ] **Step 1: 运行所有测试**

运行: `source venv/bin/activate && python -m pytest tests/ -v --tb=short`
预期: 所有测试通过

- [ ] **Step 2: 检查测试覆盖率**

运行: `source venv/bin/activate && python -m pytest tests/ --cov=app --cov-report=term-missing`
预期: 核心模块覆盖率 > 80%

- [ ] **Step 3: 最终提交**

```bash
git add .
git commit -m "feat: 完成插件系统实现"
```

---

## Summary

| Phase | Tasks | Deliverables |
|-------|-------|--------------|
| Phase 1 | Task 1-3 | 插件基类、连接器基类、SSH连接器 |
| Phase 2 | Task 4 | 插件管理器 |
| Phase 3 | Task 5 | 巡检引擎 |
| Phase 4 | Task 6 | 主机系统巡检插件 |
| Phase 5 | Task 7 | API 集成 |
| Phase 6 | Task 8 | 最终验证 |