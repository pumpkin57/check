---
title: 插件系统设计规格
date: 2026-04-06
status: draft
---

# 插件系统设计规格

## Context

资源巡检系统需要支持多种资源类型的巡检（主机、数据库、中间件、证书、对象存储）。为了实现可扩展、易维护的巡检能力，需要设计一个插件系统，让不同资源类型的巡检逻辑解耦，支持动态加载和扩展。

## 1. 设计决策

### 1.1 连接器管理

**决策：统一连接器层**

提供 SSHConnector、DBConnector 等统一连接器，插件通过连接器执行操作，不直接管理连接。

**理由：**
- 连接池可复用，减少开销
- 凭证管理统一
- 超时、重试逻辑集中处理
- 插件代码更简洁

### 1.2 插件发现与加载

**决策：自动发现 + 配置控制启用**

系统自动扫描插件目录，发现所有符合接口的插件类。通过数据库 `enabled` 字段控制是否启用。

**理由：**
- 新插件放入目录即可被发现
- 不需要的插件可禁用而不删除
- 符合现有数据模型的 `enabled` 模式

### 1.3 执行模式

**决策：混合模式（插件内同步，任务间并发）**

插件内部逻辑保持同步简单，但巡检引擎在调度多个任务时使用异步并发。

**理由：**
- 插件开发简单，不需要每个插件都处理 async
- 多资源巡检时可并发提升效率
- 与现有 APScheduler 调度器配合良好

### 1.4 指标标准化

**决策：统一指标格式**

所有插件返回标准化指标结构：

```python
{
    "name": "cpu_usage",      # 指标名
    "value": 75.5,            # 数值
    "unit": "%",              # 单位
    "status": "warning",      # normal/warning/critical
    "threshold": {"warning": 80, "critical": 90},  # 阈值
    "message": "CPU使用率 75.5%"  # 说明
}
```

**理由：**
- 指标可对比、可聚合
- 告警规则可统一匹配
- 报告展示可标准化

## 2. 架构设计

### 2.1 分层架构

```
┌─────────────────────────────────────────────────────────────┐
│                     巡检引擎 (Inspector)                      │
│         接收任务 → 选择插件 → 执行巡检 → 返回结果           │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     插件管理器 (PluginManager)                │
│         发现插件 → 加载插件 → 管理生命周期                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     巡检插件 (InspectionPlugin)               │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐          │
│  │  Host   │ │Database │ │Middleware│ │Cert/S3 │ ...      │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     连接器层 (Connectors)                      │
│      SSHConnector │ DBConnector │ HTTPClient │ Custom      │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 组件职责

| 组件 | 职责 | 文件位置 |
|------|------|----------|
| Inspector | 巡检引擎入口，协调任务执行，并发调度 | app/core/inspector.py |
| PluginManager | 插件发现、加载、生命周期管理 | app/plugins/manager.py |
| InspectionPlugin | 插件基类，定义统一接口 | app/plugins/base.py |
| Connectors | 连接器层，SSH/DB/HTTP 等 | app/connectors/*.py |

## 3. 目录结构

```
app/
├── core/
│   └── inspector.py          # 巡检引擎
├── connectors/
│   ├── __init__.py
│   ├── base.py               # 连接器基类
│   ├── ssh_connector.py      # SSH 连接器
│   └── db_connector.py       # 数据库连接器
└── plugins/
    ├── __init__.py
    ├── base.py               # 插件基类
    ├── manager.py            # 插件管理器
    └── builtin/              # 内置插件
        ├── __init__.py
        ├── host/             # 主机巡检
        │   ├── __init__.py
        │   └── system.py     # 系统指标插件
        ├── database/         # 数据库巡检
        │   ├── __init__.py
        │   └── mysql.py
        ├── middleware/       # 中间件巡检
        │   ├── __init__.py
        │   └── redis.py
        ├── certificate/      # 证书巡检
        │   └── ssl_cert.py
        └── storage/          # 存储巡检
            └── s3.py
```

## 4. 接口定义

### 4.1 插件基类

```python
# app/plugins/base.py

from abc import ABC, abstractmethod
from dataclasses import dataclass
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
    metrics: list[Metric]        # 指标列表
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

### 4.2 连接器基类

```python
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
```

### 4.3 SSH 连接器

```python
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
            logger.error(f"SSH连接失败: {e}")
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

### 4.4 数据库连接器

```python
# app/connectors/db_connector.py

import logging
import sqlalchemy
from sqlalchemy import text
from app.connectors.base import BaseConnector

logger = logging.getLogger(__name__)


class DBConnector(BaseConnector):
    """数据库连接器"""
    
    def __init__(self, host: str, port: int, credentials: dict, db_type: str = "mysql", timeout: int = 30):
        super().__init__(host, port, credentials, timeout)
        self.db_type = db_type
        self._engine = None
    
    def connect(self) -> bool:
        """建立数据库连接"""
        try:
            driver = "mysql+pymysql" if self.db_type == "mysql" else "postgresql+psycopg2"
            url = f"{driver}://{self.credentials.get('username')}:{self.credentials.get('password')}@{self.host}:{self.port}/{self.credentials.get('database', '')}"
            self._engine = sqlalchemy.create_engine(url, connect_args={"connect_timeout": self.timeout})
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            return False
    
    def execute(self, sql: str) -> list[dict]:
        """执行 SQL 查询"""
        if not self.is_connected():
            raise ConnectionError("数据库未连接")
        
        with self._engine.connect() as conn:
            result = conn.execute(text(sql))
            columns = result.keys()
            return [dict(zip(columns, row)) for row in result.fetchall()]
    
    def close(self) -> None:
        if self._engine:
            self._engine.dispose()
            self._engine = None
    
    def is_connected(self) -> bool:
        return self._engine is not None
```

## 5. 插件管理器

```python
# app/plugins/manager.py

import importlib
import inspect
from pathlib import Path
from typing import Type, Optional

from app.plugins.base import InspectionPlugin


class PluginManager:
    """插件管理器"""
    
    def __init__(self, plugin_dirs: list[str] = None):
        self.plugin_dirs = plugin_dirs or ["app/plugins/builtin"]
        self._plugins: dict[str, InspectionPlugin] = {}
        self._type_mapping: dict[str, list[str]] = {}
    
    def discover(self) -> None:
        """发现并加载所有插件"""
        for plugin_dir in self.plugin_dirs:
            self._scan_directory(Path(plugin_dir))
    
    def _scan_directory(self, directory: Path) -> None:
        """扫描目录查找插件"""
        for py_file in directory.rglob("*.py"):
            if py_file.name.startswith("_"):
                continue
            module_path = str(py_file).replace("/", ".").replace("\\", ".")[:-3]
            self._load_plugin_from_module(module_path)
    
    def _load_plugin_from_module(self, module_path: str) -> None:
        """从模块加载插件类"""
        module = importlib.import_module(module_path)
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, InspectionPlugin) and obj is not InspectionPlugin:
                plugin = obj()
                if plugin.name:
                    self._plugins[plugin.name] = plugin
                    if plugin.resource_type not in self._type_mapping:
                        self._type_mapping[plugin.resource_type] = []
                    self._type_mapping[plugin.resource_type].append(plugin.name)
    
    def get_plugin(self, name: str) -> Optional[InspectionPlugin]:
        """根据名称获取插件"""
        return self._plugins.get(name)
    
    def get_plugins_by_type(self, resource_type: str) -> list[InspectionPlugin]:
        """根据资源类型获取插件列表"""
        names = self._type_mapping.get(resource_type, [])
        return [self._plugins[n] for n in names]
    
    def list_plugins(self) -> list[dict]:
        """列出所有插件信息"""
        return [
            {"name": p.name, "version": p.version, "resource_type": p.resource_type}
            for p in self._plugins.values()
        ]
```

## 6. 巡检引擎

```python
# app/core/inspector.py

import time
from typing import Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.plugins.manager import get_plugin_manager
from app.plugins.base import InspectionResult, MetricStatus
from app.connectors.ssh_connector import SSHConnector
from app.connectors.db_connector import DBConnector
from app.models.resource import Resource


class Inspector:
    """巡检引擎"""
    
    def __init__(self, max_workers: int = 10):
        self.plugin_manager = get_plugin_manager()
        self.max_workers = max_workers
    
    def inspect_resource(self, resource: Resource, plugin_name: str = None) -> InspectionResult:
        """巡检单个资源"""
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
            self._close_connectors(connectors)
    
    def inspect_resources(self, resources: list[Resource]) -> list[InspectionResult]:
        """并发巡检多个资源"""
        results = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_resource = {
                executor.submit(self.inspect_resource, r): r
                for r in resources
            }
            for future in as_completed(future_to_resource):
                try:
                    results.append(future.result())
                except Exception as e:
                    resource = future_to_resource[future]
                    results.append(InspectionResult(
                        resource_id=resource.id,
                        resource_name=resource.name,
                        resource_type=resource.type,
                        status=MetricStatus.CRITICAL,
                        metrics=[],
                        message=f"巡检异常: {str(e)}"
                    ))
        return results
    
    def _create_connectors(self, resource: Resource) -> dict:
        """根据资源类型创建连接器"""
        connectors = {}
        if resource.type in ("host", "middleware"):
            connectors["ssh"] = SSHConnector(
                host=resource.host,
                port=resource.port or 22,
                credentials=resource.credentials or {}
            )
        if resource.type == "database":
            db_type = resource.tags.get("engine", "mysql") if resource.tags else "mysql"
            connectors["db"] = DBConnector(
                host=resource.host,
                port=resource.port or 3306,
                credentials=resource.credentials or {},
                db_type=db_type
            )
        return connectors
    
    def _close_connectors(self, connectors: dict) -> None:
        """关闭所有连接器"""
        for connector in connectors.values():
            try:
                connector.close()
            except Exception:
                pass
```

## 7. 内置插件列表

### 7.1 第一期实现（本次）

| 插件 | 资源类型 | 指标 |
|------|----------|------|
| HostSystemPlugin | host | cpu_usage, memory_usage, disk_usage, system_load |
| MySQLPlugin | database | connections, qps, slow_queries, buffer_pool_hit_rate |
| RedisPlugin | middleware | memory_usage, connected_clients, hit_rate, keys |

### 7.2 第二期实现（后续）

| 插件 | 资源类型 | 指标 |
|------|----------|------|
| PostgreSQLPlugin | database | connections, dead_tuples, index_hit_rate |
| NginxPlugin | middleware | active_connections, requests_per_second |
| SSLCertPlugin | certificate | expiry_days, chain_valid |
| S3Plugin | storage | bucket_size, object_count |

## 8. 依赖说明

### 8.1 运行时依赖

```txt
# 添加到 requirements.txt
paramiko==3.4.0        # SSH 连接
pymysql==1.1.0         # MySQL 驱动
psycopg2-binary==2.9.9 # PostgreSQL 驱动（可选）
redis==5.0.0           # Redis 客户端（中间件插件用）
```

### 8.2 测试依赖

```txt
# requirements-test.txt
pytest==7.4.4
pytest-mock==3.12.0
testcontainers==3.7.0  # Docker 容器测试
```

## 9. 测试策略

### 9.1 单元测试

- 每个插件的 `check()` 方法
- 连接器的 `connect()`, `execute()`, `close()` 方法
- PluginManager 的插件发现逻辑
- Inspector 的状态计算逻辑

### 9.2 集成测试

- 使用 Docker 容器模拟目标资源
- 完整的巡检流程测试
- 并发巡检测试

### 9.3 测试依赖

```txt
# requirements-test.txt
pytest==7.4.4
pytest-mock==3.12.0
testcontainers==3.7.0  # Docker 容器测试
```

## 10. 扩展方式

### 10.1 添加新插件

1. 在 `app/plugins/builtin/` 对应目录创建 Python 文件
2. 继承 `InspectionPlugin` 类
3. 实现 `check()` 方法
4. 设置 `name`, `version`, `resource_type` 属性
5. 系统自动发现并加载

### 10.2 添加新连接器

1. 在 `app/connectors/` 创建新的连接器文件
2. 继承 `BaseConnector` 类
3. 实现 `connect()`, `close()`, `is_connected()` 方法
4. 在 Inspector 中注册到 `_create_connectors()`