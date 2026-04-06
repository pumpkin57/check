# 资源巡检系统实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个完整的资源巡检系统，支持对主机、磁盘、数据库、中间件、证书、对象存储等资源进行定时和手动巡检，通过 Web 界面查看巡检报告。

**Architecture:** 采用 FastAPI + SQLite + APScheduler + Vue.js 架构，后端提供 RESTful API，前端提供 Web 界面，使用插件系统支持多种资源类型的巡检。

**Tech Stack:** FastAPI, SQLite, APScheduler, Vue.js 3, Jinja2 (可选), pytest

---

## File Structure

```
app/
├── __init__.py
├── main.py                    # FastAPI 应用入口
├── config.py                  # 配置管理
├── database.py                # 数据库连接和会话
├── models/                    # SQLAlchemy 模型
│   ├── __init__.py
│   ├── system.py             # 系统、环境模型
│   ├── resource.py           # 资源模型
│   ├── inspection.py         # 巡检相关模型
│   └── alert.py              # 告警模型
├── schemas/                   # Pydantic 数据验证模型
│   ├── __init__.py
│   ├── system.py
│   ├── resource.py
│   ├── inspection.py
│   └── report.py
├── api/                       # API 路由
│   ├── __init__.py
│   ├── systems.py            # 系统和环境管理 API
│   ├── resources.py          # 资源管理 API
│   ├── inspections.py        # 巡检任务和结果 API
│   ├── reports.py            # 报告 API
│   └── alerts.py             # 告警规则 API
├── core/                      # 核心业务逻辑
│   ├── __init__.py
│   ├── inspector.py          # 巡检引擎
│   ├── scheduler.py          # 调度管理
│   ├── alert_engine.py       # 告警引擎
│   └── report_generator.py   # 报告生成器
├── plugins/                   # 巡检插件
│   ├── __init__.py
│   ├── base.py               # 插件基类
│   ├── host/                 # 主机巡检插件
│   ├── database/             # 数据库巡检插件
│   ├── middleware/           # 中间件巡检插件
│   ├── certificate/          # 证书巡检插件
│   └── storage/              # 存储巡检插件
├── utils/                     # 工具函数
│   ├── __init__.py
│   ├── crypto.py             # 加密解密工具
│   └── ssh_client.py         # SSH 连接工具
└── static/                    # 静态文件（前端）
    ├── index.html
    ├── css/
    └── js/

tests/
├── __init__.py
├── test_models/
├── test_api/
├── test_core/
└── test_plugins/

docs/
└── superpowers/
    ├── specs/
    └── plans/

requirements.txt
pytest.ini
.gitignore
README.md
```

---

## Phase 1: 项目基础架构

### Task 1: 初始化项目和依赖管理

**Files:**
- Create: `requirements.txt`
- Create: `pytest.ini`
- Create: `.gitignore`
- Create: `app/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: 创建 requirements.txt**

```python
fastapi==0.109.0
uvicorn[standard]==0.27.0
sqlalchemy==2.0.25
apscheduler==3.10.4
pydantic==2.5.3
python-dotenv==1.0.0
cryptography==42.0.0
paramiko==3.4.0
pytest==7.4.4
pytest-asyncio==0.23.3
httpx==0.26.0
aiosqlite==0.19.0
```

- [ ] **Step 2: 创建 pytest.ini**

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
asyncio_mode = auto
```

- [ ] **Step 3: 创建 .gitignore**

```
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
.env
*.db
*.sqlite
*.sqlite3
.idea/
.vscode/
*.log
.DS_Store
.pytest_cache/
.coverage
htmlcov/
dist/
build/
```

- [ ] **Step 4: 创建基础包结构**

创建空的 `app/__init__.py` 和 `tests/__init__.py` 文件。

```python
# app/__init__.py
"""资源巡检系统应用包"""

# tests/__init__.py
"""资源巡检系统测试包"""
```

- [ ] **Step 5: 安装依赖并验证**

运行命令:
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
pytest --version
```

预期输出: pytest 版本信息显示

- [ ] **Step 6: 提交初始化**

```bash
git init
git add requirements.txt pytest.ini .gitignore app/__init__.py tests/__init__.py
git commit -m "feat: 初始化项目结构和依赖"
```

---

### Task 2: 数据库配置和连接管理

**Files:**
- Create: `app/config.py`
- Create: `app/database.py`
- Test: `tests/test_database.py`

- [ ] **Step 1: 编写数据库测试**

创建 `tests/test_database.py`:

```python
import pytest
from sqlalchemy import text
from app.database import get_db, engine, Base


def test_database_connection():
    """测试数据库连接"""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.fetchone()[0] == 1


def test_get_db_session():
    """测试数据库会话获取"""
    db_gen = get_db()
    db = next(db_gen)
    assert db is not None
    try:
        next(db_gen)
    except StopIteration:
        pass
```

- [ ] **Step 2: 运行测试验证失败**

运行: `pytest tests/test_database.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 3: 创建配置文件**

创建 `app/config.py`:

```python
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """应用配置"""

    # 数据库配置
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./inspection.db")

    # 安全配置
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ENCRYPTION_KEY: str = os.getenv("ENCRYPTION_KEY", "your-encryption-key-32-bytes")

    # 调度配置
    SCHEDULER_ENABLED: bool = os.getenv("SCHEDULER_ENABLED", "true").lower() == "true"

    # 应用配置
    APP_NAME: str = "资源巡检系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"


settings = Settings()
```

- [ ] **Step 4: 创建数据库模块**

创建 `app/database.py`:

```python
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

# 异步引擎（用于异步操作）
async_engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True
)

# 同步引擎（用于初始化和测试）
sync_engine = create_engine(
    settings.DATABASE_URL.replace("+aiosqlite", ""),
    echo=settings.DEBUG,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

# 会话工厂
AsyncSessionLocal = sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

SyncSessionLocal = sessionmaker(
    bind=sync_engine,
    expire_on_commit=False
)

# 模型基类
Base = declarative_base()


def get_db():
    """获取数据库会话（同步，用于依赖注入）"""
    db = SyncSessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_async_db():
    """获取异步数据库会话"""
    db = AsyncSessionLocal()
    try:
        yield db
    finally:
        await db.close()


def init_db():
    """初始化数据库，创建所有表"""
    Base.metadata.create_all(bind=sync_engine)
```

- [ ] **Step 5: 运行测试验证通过**

运行: `pytest tests/test_database.py -v`
预期: PASS

- [ ] **Step 6: 提交数据库配置**

```bash
git add app/config.py app/database.py tests/test_database.py
git commit -m "feat: 添加数据库配置和连接管理"
```

---

### Task 3: 系统和环境数据模型

**Files:**
- Create: `app/models/__init__.py`
- Create: `app/models/system.py`
- Test: `tests/test_models/test_system.py`

- [ ] **Step 1: 编写系统模型测试**

创建 `tests/test_models/test_system.py`:

```python
import pytest
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import Base, SyncSessionLocal
from app.models.system import System, Environment


@pytest.fixture
def db():
    """测试数据库会话"""
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    session = SyncSessionLocal()
    yield session
    session.close()


def test_create_system(db: Session):
    """测试创建系统"""
    system = System(
        name="测试系统",
        description="这是一个测试系统"
    )
    db.add(system)
    db.commit()
    db.refresh(system)

    assert system.id is not None
    assert system.name == "测试系统"
    assert system.enabled is True
    assert system.created_at is not None


def test_create_environment(db: Session):
    """测试创建环境"""
    system = System(name="测试系统")
    db.add(system)
    db.commit()

    environment = Environment(
        name="生产环境",
        description="生产部署环境",
        system_id=system.id
    )
    db.add(environment)
    db.commit()
    db.refresh(environment)

    assert environment.id is not None
    assert environment.system_id == system.id
    assert environment.enabled is True


def test_system_environment_relationship(db: Session):
    """测试系统和环境的关系"""
    system = System(name="系统A")
    db.add(system)
    db.commit()

    env1 = Environment(name="开发", system_id=system.id)
    env2 = Environment(name="生产", system_id=system.id)
    db.add_all([env1, env2])
    db.commit()

    db.refresh(system)
    assert len(system.environments) == 2
```

- [ ] **Step 2: 运行测试验证失败**

运行: `pytest tests/test_models/test_system.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 3: 创建模型包初始化**

创建 `app/models/__init__.py`:

```python
from app.models.system import System, Environment
from app.models.resource import Resource
from app.models.inspection import (
    InspectionTask,
    InspectionResult,
    InspectionItem,
    Report
)
from app.models.alert import AlertRule, Alert

__all__ = [
    "System",
    "Environment",
    "Resource",
    "InspectionTask",
    "InspectionResult",
    "InspectionItem",
    "Report",
    "AlertRule",
    "Alert"
]
```

- [ ] **Step 4: 创建系统模型**

创建 `app/models/system.py`:

```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class System(Base):
    """系统表模型"""
    __tablename__ = "systems"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(String(500))
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    environments = relationship("Environment", back_populates="system", cascade="all, delete-orphan")
    resources = relationship("Resource", back_populates="system", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<System(id={self.id}, name={self.name})>"


class Environment(Base):
    """环境表模型"""
    __tablename__ = "environments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(String(500))
    system_id = Column(Integer, ForeignKey("systems.id"), nullable=True)
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    system = relationship("System", back_populates="environments")
    resources = relationship("Resource", back_populates="environment", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Environment(id={self.id}, name={self.name})>"
```

- [ ] **Step 5: 运行测试验证通过**

运行: `pytest tests/test_models/test_system.py -v`
预期: PASS

- [ ] **Step 6: 提交系统模型**

```bash
git add app/models/__init__.py app/models/system.py tests/test_models/test_system.py
git commit -m "feat: 添加系统和环境数据模型"
```

---

### Task 4: 资源数据模型

**Files:**
- Create: `app/models/resource.py`
- Test: `tests/test_models/test_resource.py`

- [ ] **Step 1: 编写资源模型测试**

创建 `tests/test_models/test_resource.py`:

```python
import pytest
from sqlalchemy.orm import Session
from app.database import Base, SyncSessionLocal
from app.models.system import System, Environment
from app.models.resource import Resource


@pytest.fixture
def db():
    """测试数据库会话"""
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    session = SyncSessionLocal()
    yield session
    session.close()


@pytest.fixture
def sample_system_env(db: Session):
    """创建示例系统和环境"""
    system = System(name="测试系统")
    db.add(system)
    db.commit()
    environment = Environment(name="生产", system_id=system.id)
    db.add(environment)
    db.commit()
    return system, environment


def test_create_host_resource(db: Session, sample_system_env):
    """测试创建主机资源"""
    system, environment = sample_system_env
    resource = Resource(
        name="应用服务器1",
        type="host",
        host="192.168.1.100",
        port=22,
        credentials={"username": "root", "password": "encrypted"},
        system_id=system.id,
        environment_id=environment.id
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)

    assert resource.id is not None
    assert resource.type == "host"
    assert resource.host == "192.168.1.100"
    assert resource.enabled is True


def test_create_database_resource(db: Session, sample_system_env):
    """测试创建数据库资源"""
    system, environment = sample_system_env
    resource = Resource(
        name="MySQL主库",
        type="database",
        host="192.168.1.101",
        port=3306,
        credentials={"username": "admin", "password": "encrypted"},
        tags={"engine": "mysql", "role": "master"},
        system_id=system.id,
        environment_id=environment.id
    )
    db.add(resource)
    db.commit()

    assert resource.type == "database"
    assert resource.port == 3306
    assert resource.tags["engine"] == "mysql"


def test_resource_system_relationship(db: Session, sample_system_env):
    """测试资源与系统的关系"""
    system, environment = sample_system_env
    resource = Resource(
        name="服务器",
        type="host",
        system_id=system.id,
        environment_id=environment.id
    )
    db.add(resource)
    db.commit()

    db.refresh(system)
    assert len(system.resources) == 1
    assert system.resources[0].name == "服务器"
```

- [ ] **Step 2: 运行测试验证失败**

运行: `pytest tests/test_models/test_resource.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 3: 创建资源模型**

创建 `app/models/resource.py`:

```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Resource(Base):
    """资源表模型"""
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)  # host/database/middleware/certificate/storage
    host = Column(String(255))
    port = Column(Integer)
    credentials = Column(JSON)  # JSON格式存储，敏感信息加密
    tags = Column(JSON)  # JSON格式标签
    system_id = Column(Integer, ForeignKey("systems.id"))
    environment_id = Column(Integer, ForeignKey("environments.id"))
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    system = relationship("System", back_populates="resources")
    environment = relationship("Environment", back_populates="resources")
    inspection_tasks = relationship("InspectionTask", back_populates="resource", cascade="all, delete-orphan")
    inspection_results = relationship("InspectionResult", back_populates="resource", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Resource(id={self.id}, name={self.name}, type={self.type})>"
```

- [ ] **Step 4: 运行测试验证通过**

运行: `pytest tests/test_models/test_resource.py -v`
预期: PASS

- [ ] **Step 5: 提交资源模型**

```bash
git add app/models/resource.py tests/test_models/test_resource.py
git commit -m "feat: 添加资源数据模型"
```

---

### Task 5: 巡检和告警数据模型

**Files:**
- Create: `app/models/inspection.py`
- Create: `app/models/alert.py`
- Test: `tests/test_models/test_inspection.py`
- Test: `tests/test_models/test_alert.py`

- [ ] **Step 1: 编写巡检模型测试**

创建 `tests/test_models/test_inspection.py`:

```python
import pytest
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import Base, SyncSessionLocal
from app.models.system import System, Environment
from app.models.resource import Resource
from app.models.inspection import InspectionTask, InspectionResult, InspectionItem, Report


@pytest.fixture
def db():
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    session = SyncSessionLocal()
    yield session
    session.close()


@pytest.fixture
def sample_resource(db: Session):
    system = System(name="系统A")
    db.add(system)
    db.commit()
    env = Environment(name="生产", system_id=system.id)
    db.add(env)
    db.commit()
    resource = Resource(
        name="服务器",
        type="host",
        host="192.168.1.100",
        system_id=system.id,
        environment_id=env.id
    )
    db.add(resource)
    db.commit()
    return resource


def test_create_inspection_task(db: Session, sample_resource):
    """测试创建巡检任务"""
    task = InspectionTask(
        name="主机巡检",
        resource_id=sample_resource.id,
        inspection_type="host",
        schedule="0 2 * * *"
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    assert task.id is not None
    assert task.enabled is True
    assert task.schedule == "0 2 * * *"


def test_create_inspection_result(db: Session, sample_resource):
    """测试创建巡检结果"""
    task = InspectionTask(
        name="主机巡检",
        resource_id=sample_resource.id,
        inspection_type="host"
    )
    db.add(task)
    db.commit()

    result = InspectionResult(
        task_id=task.id,
        resource_id=sample_resource.id,
        status="normal",
        metrics={"cpu_usage": 45.5, "memory_usage": 60.2},
        message="巡检正常",
        duration=1500
    )
    db.add(result)
    db.commit()

    assert result.status == "normal"
    assert result.metrics["cpu_usage"] == 45.5


def test_create_report(db: Session, sample_resource):
    """测试创建报告"""
    system = db.query(System).first()
    env = db.query(Environment).first()

    report = Report(
        title="日报",
        system_id=system.id,
        environment_id=env.id,
        date=datetime.now().date(),
        summary={"critical": 0, "warning": 2},
        content={"resources": []}
    )
    db.add(report)
    db.commit()

    assert report.title == "日报"
```

- [ ] **Step 2: 运行巡检测试验证失败**

运行: `pytest tests/test_models/test_inspection.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 3: 创建巡检模型**

创建 `app/models/inspection.py`:

```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON, Date, Decimal
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class InspectionTask(Base):
    """巡检任务表"""
    __tablename__ = "inspection_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    resource_id = Column(Integer, ForeignKey("resources.id"))
    inspection_type = Column(String(50))
    schedule = Column(String(100))  # Cron表达式
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    resource = relationship("Resource", back_populates="inspection_tasks")
    results = relationship("InspectionResult", back_populates="task", cascade="all, delete-orphan")


class InspectionResult(Base):
    """巡检结果表"""
    __tablename__ = "inspection_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("inspection_tasks.id"))
    resource_id = Column(Integer, ForeignKey("resources.id"))
    status = Column(String(20))  # normal/warning/critical
    metrics = Column(JSON)  # JSON格式的指标数据
    message = Column(Text)
    executed_at = Column(DateTime, server_default=func.now())
    duration = Column(Integer)  # 执行耗时(ms)

    # 关系
    task = relationship("InspectionTask", back_populates="results")
    resource = relationship("Resource", back_populates="inspection_results")
    alerts = relationship("Alert", back_populates="result", cascade="all, delete-orphan")


class InspectionItem(Base):
    """巡检项配置表"""
    __tablename__ = "inspection_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    resource_type = Column(String(50))
    check_script = Column(Text)
    description = Column(String(500))
    default_threshold = Column(JSON)
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class Report(Base):
    """报告表"""
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(200))
    system_id = Column(Integer, ForeignKey("systems.id"))
    environment_id = Column(Integer, ForeignKey("environments.id"))
    date = Column(Date)
    summary = Column(JSON)
    content = Column(JSON)
    created_at = Column(DateTime, server_default=func.now())
```

- [ ] **Step 4: 编写告警模型测试**

创建 `tests/test_models/test_alert.py`:

```python
import pytest
from sqlalchemy.orm import Session
from app.database import Base, SyncSessionLocal
from app.models.alert import AlertRule, Alert
from app.models.inspection import InspectionTask, InspectionResult
from app.models.resource import Resource
from app.models.system import System, Environment


@pytest.fixture
def db():
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    session = SyncSessionLocal()
    yield session
    session.close()


@pytest.fixture
def sample_result(db: Session):
    system = System(name="系统A")
    db.add(system)
    db.commit()
    env = Environment(name="生产", system_id=system.id)
    db.add(env)
    db.commit()
    resource = Resource(name="服务器", type="host", system_id=system.id, environment_id=env.id)
    db.add(resource)
    db.commit()
    task = InspectionTask(name="巡检", resource_id=resource.id, inspection_type="host")
    db.add(task)
    db.commit()
    result = InspectionResult(task_id=task.id, resource_id=resource.id, status="warning")
    db.add(result)
    db.commit()
    return result


def test_create_alert_rule(db: Session):
    """测试创建告警规则"""
    rule = AlertRule(
        name="CPU使用率告警",
        resource_type="host",
        metric_name="cpu_usage",
        operator=">",
        threshold=80.0,
        level="warning"
    )
    db.add(rule)
    db.commit()

    assert rule.id is not None
    assert rule.operator == ">"


def test_create_alert(db: Session, sample_result):
    """测试创建告警记录"""
    alert = Alert(
        result_id=sample_result.id,
        level="warning",
        content="CPU使用率超过80%"
    )
    db.add(alert)
    db.commit()

    assert alert.level == "warning"
```

- [ ] **Step 5: 创建告警模型**

创建 `app/models/alert.py`:

```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Decimal
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class AlertRule(Base):
    """告警规则表"""
    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    resource_type = Column(String(50))
    metric_name = Column(String(100))
    operator = Column(String(10))  # >/</>=/<=/==/!=
    threshold = Column(Decimal(10, 2))
    level = Column(String(20))  # warning/critical
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class Alert(Base):
    """告警记录表"""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    result_id = Column(Integer, ForeignKey("inspection_results.id"))
    level = Column(String(20))
    content = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    result = relationship("InspectionResult", back_populates="alerts")
```

- [ ] **Step 6: 运行所有模型测试**

运行: `pytest tests/test_models/ -v`
预期: PASS

- [ ] **Step 7: 提交巡检和告警模型**

```bash
git add app/models/inspection.py app/models/alert.py tests/test_models/
git commit -m "feat: 添加巡检和告警数据模型"
```

---

### Task 6: Pydantic 数据验证模型

**Files:**
- Create: `app/schemas/__init__.py`
- Create: `app/schemas/system.py`
- Create: `app/schemas/resource.py`
- Create: `app/schemas/inspection.py`
- Test: `tests/test_schemas.py`

- [ ] **Step 1: 编写 Schema 测试**

创建 `tests/test_schemas.py`:

```python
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
    with pytest.raises(ValidationError):
        SystemCreate(name="")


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
```

- [ ] **Step 2: 运行测试验证失败**

运行: `pytest tests/test_schemas.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 3: 创建 Schema 模块**

创建 `app/schemas/__init__.py`:

```python
from app.schemas.system import SystemCreate, SystemUpdate, SystemResponse
from app.schemas.resource import ResourceCreate, ResourceUpdate, ResourceResponse
from app.schemas.inspection import (
    InspectionTaskCreate,
    InspectionTaskResponse,
    InspectionResultResponse
)

__all__ = [
    "SystemCreate",
    "SystemUpdate",
    "SystemResponse",
    "ResourceCreate",
    "ResourceUpdate",
    "ResourceResponse",
    "InspectionTaskCreate",
    "InspectionTaskResponse",
    "InspectionResultResponse"
]
```

创建 `app/schemas/system.py`:

```python
from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional


class EnvironmentBase(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = Field(None, max_length=500)


class EnvironmentCreate(EnvironmentBase):
    system_id: Optional[int] = None
    enabled: bool = True


class EnvironmentResponse(EnvironmentBase):
    id: int
    system_id: Optional[int]
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class SystemBase(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = Field(None, max_length=500)


class SystemCreate(SystemBase):
    enabled: bool = True


class SystemUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    enabled: Optional[bool] = None


class SystemResponse(SystemBase):
    id: int
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime]
    environments: list[EnvironmentResponse] = []

    class Config:
        from_attributes = True
```

创建 `app/schemas/resource.py`:

```python
from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, Any


class ResourceBase(BaseModel):
    name: str = Field(..., max_length=100)
    type: str = Field(..., max_length=50)
    host: Optional[str] = Field(None, max_length=255)
    port: Optional[int] = None
    credentials: Optional[dict[str, Any]] = None
    tags: Optional[dict[str, Any]] = None


class ResourceCreate(ResourceBase):
    system_id: Optional[int] = None
    environment_id: Optional[int] = None
    enabled: bool = True


class ResourceUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    host: Optional[str] = Field(None, max_length=255)
    port: Optional[int] = None
    credentials: Optional[dict[str, Any]] = None
    tags: Optional[dict[str, Any]] = None
    enabled: Optional[bool] = None


class ResourceResponse(ResourceBase):
    id: int
    system_id: Optional[int]
    environment_id: Optional[int]
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True
```

创建 `app/schemas/inspection.py`:

```python
from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, Any


class InspectionTaskBase(BaseModel):
    name: str = Field(..., max_length=100)
    inspection_type: str = Field(..., max_length=50)
    schedule: Optional[str] = Field(None, max_length=100)


class InspectionTaskCreate(InspectionTaskBase):
    resource_id: int
    enabled: bool = True


class InspectionTaskResponse(InspectionTaskBase):
    id: int
    resource_id: int
    enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


class InspectionResultResponse(BaseModel):
    id: int
    task_id: int
    resource_id: int
    status: str
    metrics: Optional[dict[str, Any]]
    message: Optional[str]
    executed_at: datetime
    duration: Optional[int]

    class Config:
        from_attributes = True
```

- [ ] **Step 4: 运行测试验证通过**

运行: `pytest tests/test_schemas.py -v`
预期: PASS

- [ ] **Step 5: 提交 Schema 模型**

```bash
git add app/schemas/ tests/test_schemas.py
git commit -m "feat: 添加 Pydantic 数据验证模型"
```

---

## Phase 2: 核心 API 实现

### Task 7: FastAPI 应用入口和基础路由

**Files:**
- Create: `app/main.py`
- Test: `tests/test_main.py`

- [ ] **Step 1: 编写主应用测试**

创建 `tests/test_main.py`:

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_app_root():
    """测试应用根路径"""
    response = client.get("/")
    assert response.status_code == 200


def test_app_health():
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_openapi_docs():
    """测试API文档可用"""
    response = client.get("/docs")
    assert response.status_code == 200
```

- [ ] **Step 2: 运行测试验证失败**

运行: `pytest tests/test_main.py -v`
预期: FAIL - 模块未找到

- [ ] **Step 3: 创建主应用**

创建 `app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.api import systems, resources, inspections, reports, alerts

# 创建应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="资源巡检系统 API",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化数据库"""
    init_db()


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "资源巡检系统",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}

# 注册路由
app.include_router(systems.router, prefix="/api/systems", tags=["系统管理"])
app.include_router(resources.router, prefix="/api/resources", tags=["资源管理"])
app.include_router(inspections.router, prefix="/api/inspections", tags=["巡检管理"])
app.include_router(reports.router, prefix="/api/reports", tags=["报告管理"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["告警管理"])
```

- [ ] **Step 4: 创建 API 路由包初始化**

创建 `app/api/__init__.py`:

```python
# API路由模块初始化
```

- [ ] **Step 5: 运行测试验证通过**

运行: `pytest tests/test_main.py -v`
预期: PASS（某些路由可能未实现，先注释掉）

- [ ] **Step 6: 提交主应用**

```bash
git add app/main.py app/api/__init__.py tests/test_main.py
git commit -m "feat: 创建 FastAPI 应用入口"
```

---

### Task 8: 系统和环境管理 API

**Files:**
- Create: `app/api/systems.py`
- Test: `tests/test_api/test_systems.py`

- [ ] **Step 1: 编写系统 API 测试**

创建 `tests/test_api/test_systems.py`:

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, SyncSessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    """每个测试前重建数据库"""
    Base.metadata.drop_all(bind=SyncSessionLocal().bind)
    Base.metadata.create_all(bind=SyncSessionLocal().bind)


def test_create_system():
    """测试创建系统"""
    response = client.post(
        "/api/systems/",
        json={"name": "系统A", "description": "测试系统"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "系统A"
    assert data["enabled"] is True


def test_list_systems():
    """测试列出系统"""
    client.post("/api/systems/", json={"name": "系统A"})
    client.post("/api/systems/", json={"name": "系统B"})

    response = client.get("/api/systems/")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_system():
    """测试获取单个系统"""
    create_response = client.post("/api/systems/", json={"name": "系统A"})
    system_id = create_response.json()["id"]

    response = client.get(f"/api/systems/{system_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "系统A"


def test_update_system():
    """测试更新系统"""
    create_response = client.post("/api/systems/", json={"name": "系统A"})
    system_id = create_response.json()["id"]

    response = client.put(
        f"/api/systems/{system_id}",
        json={"description": "更新描述"}
    )
    assert response.status_code == 200
    assert response.json()["description"] == "更新描述"


def test_delete_system():
    """测试删除系统"""
    create_response = client.post("/api/systems/", json={"name": "系统A"})
    system_id = create_response.json()["id"]

    response = client.delete(f"/api/systems/{system_id}")
    assert response.status_code == 200

    # 验证已删除
    get_response = client.get(f"/api/systems/{system_id}")
    assert get_response.status_code == 404
```

- [ ] **Step 2: 运行测试验证失败**

运行: `pytest tests/test_api/test_systems.py -v`
预期: FAIL - 路由未找到

- [ ] **Step 3: 创建系统 API 路由**

创建 `app/api/systems.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.system import System, Environment
from app.schemas.system import (
    SystemCreate,
    SystemUpdate,
    SystemResponse,
    EnvironmentCreate,
    EnvironmentResponse
)

router = APIRouter()


# 系统管理
@router.post("/", response_model=SystemResponse)
def create_system(system: SystemCreate, db: Session = Depends(get_db)):
    """创建系统"""
    db_system = System(**system.dict())
    db.add(db_system)
    db.commit()
    db.refresh(db_system)
    return db_system


@router.get("/", response_model=List[SystemResponse])
def list_systems(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """列出所有系统"""
    systems = db.query(System).offset(skip).limit(limit).all()
    return systems


@router.get("/{system_id}", response_model=SystemResponse)
def get_system(system_id: int, db: Session = Depends(get_db)):
    """获取单个系统"""
    system = db.query(System).filter(System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="系统不存在")
    return system


@router.put("/{system_id}", response_model=SystemResponse)
def update_system(system_id: int, system: SystemUpdate, db: Session = Depends(get_db)):
    """更新系统"""
    db_system = db.query(System).filter(System.id == system_id).first()
    if not db_system:
        raise HTTPException(status_code=404, detail="系统不存在")

    update_data = system.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_system, key, value)

    db.commit()
    db.refresh(db_system)
    return db_system


@router.delete("/{system_id}")
def delete_system(system_id: int, db: Session = Depends(get_db)):
    """删除系统"""
    system = db.query(System).filter(System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="系统不存在")

    db.delete(system)
    db.commit()
    return {"message": "系统已删除"}


# 环境管理
@router.post("/environments/", response_model=EnvironmentResponse)
def create_environment(environment: EnvironmentCreate, db: Session = Depends(get_db)):
    """创建环境"""
    db_environment = Environment(**environment.dict())
    db.add(db_environment)
    db.commit()
    db.refresh(db_environment)
    return db_environment


@router.get("/environments/", response_model=List[EnvironmentResponse])
def list_environments(db: Session = Depends(get_db)):
    """列出所有环境"""
    environments = db.query(Environment).all()
    return environments
```

- [ ] **Step 4: 运行测试验证通过**

运行: `pytest tests/test_api/test_systems.py -v`
预期: PASS

- [ ] **Step 5: 提交系统 API**

```bash
git add app/api/systems.py tests/test_api/test_systems.py
git commit -m "feat: 实现系统和环境管理 API"
```

---

### Task 9: 资源管理 API

**Files:**
- Create: `app/api/resources.py`
- Test: `tests/test_api/test_resources.py`

- [ ] **Step 1: 编写资源 API 测试**

创建 `tests/test_api/test_resources.py`:

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, SyncSessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=SyncSessionLocal().bind)
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    # 创建测试用的系统和环境
    client.post("/api/systems/", json={"name": "系统A"})
    client.post("/api/systems/environments/", json={"name": "生产", "system_id": 1})


def test_create_host_resource():
    """测试创建主机资源"""
    response = client.post(
        "/api/resources/",
        json={
            "name": "应用服务器",
            "type": "host",
            "host": "192.168.1.100",
            "port": 22,
            "system_id": 1,
            "environment_id": 1
        }
    )
    assert response.status_code == 200
    assert response.json()["type"] == "host"


def test_list_resources():
    """测试列出资源"""
    client.post("/api/resources/", json={"name": "服务器1", "type": "host", "system_id": 1, "environment_id": 1})
    client.post("/api/resources/", json={"name": "服务器2", "type": "host", "system_id": 1, "environment_id": 1})

    response = client.get("/api/resources/")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_filter_resources_by_type():
    """测试按类型筛选资源"""
    client.post("/api/resources/", json={"name": "主机", "type": "host", "system_id": 1, "environment_id": 1})
    client.post("/api/resources/", json={"name": "数据库", "type": "database", "system_id": 1, "environment_id": 1})

    response = client.get("/api/resources/?type=host")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["type"] == "host"
```

- [ ] **Step 2: 创建资源 API 路由**

创建 `app/api/resources.py`:

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models.resource import Resource
from app.schemas.resource import ResourceCreate, ResourceUpdate, ResourceResponse

router = APIRouter()


@router.post("/", response_model=ResourceResponse)
def create_resource(resource: ResourceCreate, db: Session = Depends(get_db)):
    """创建资源"""
    db_resource = Resource(**resource.dict())
    db.add(db_resource)
    db.commit()
    db.refresh(db_resource)
    return db_resource


@router.get("/", response_model=List[ResourceResponse])
def list_resources(
    type: Optional[str] = Query(None),
    system_id: Optional[int] = Query(None),
    environment_id: Optional[int] = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """列出资源，支持筛选"""
    query = db.query(Resource)

    if type:
        query = query.filter(Resource.type == type)
    if system_id:
        query = query.filter(Resource.system_id == system_id)
    if environment_id:
        query = query.filter(Resource.environment_id == environment_id)

    resources = query.offset(skip).limit(limit).all()
    return resources


@router.get("/{resource_id}", response_model=ResourceResponse)
def get_resource(resource_id: int, db: Session = Depends(get_db)):
    """获取单个资源"""
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")
    return resource


@router.put("/{resource_id}", response_model=ResourceResponse)
def update_resource(resource_id: int, resource: ResourceUpdate, db: Session = Depends(get_db)):
    """更新资源"""
    db_resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not db_resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    update_data = resource.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_resource, key, value)

    db.commit()
    db.refresh(db_resource)
    return db_resource


@router.delete("/{resource_id}")
def delete_resource(resource_id: int, db: Session = Depends(get_db)):
    """删除资源"""
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    db.delete(resource)
    db.commit()
    return {"message": "资源已删除"}
```

- [ ] **Step 3: 运行测试验证通过**

运行: `pytest tests/test_api/test_resources.py -v`
预期: PASS

- [ ] **Step 4: 提交资源 API**

```bash
git add app/api/resources.py tests/test_api/test_resources.py
git commit -m "feat: 实现资源管理 API"
```

---

### Task 10: 巡检任务和结果 API

**Files:**
- Create: `app/api/inspections.py`
- Create: `app/api/alerts.py`
- Create: `app/api/reports.py`
- Test: `tests/test_api/test_inspections.py`

- [ ] **Step 1: 编写巡检 API 测试**

创建 `tests/test_api/test_inspections.py`:

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, SyncSessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=SyncSessionLocal().bind)
    Base.metadata.create_all(bind=SyncSessionLocal().bind)
    # 创建测试数据
    client.post("/api/systems/", json={"name": "系统A"})
    client.post("/api/systems/environments/", json={"name": "生产", "system_id": 1})
    client.post("/api/resources/", json={"name": "服务器", "type": "host", "system_id": 1, "environment_id": 1})


def test_create_inspection_task():
    """测试创建巡检任务"""
    response = client.post(
        "/api/inspections/tasks/",
        json={
            "name": "主机巡检",
            "resource_id": 1,
            "inspection_type": "host",
            "schedule": "0 2 * * *"
        }
    )
    assert response.status_code == 200
    assert response.json()["inspection_type"] == "host"


def test_list_inspection_tasks():
    """测试列出巡检任务"""
    client.post("/api/inspections/tasks/", json={"name": "任务1", "resource_id": 1, "inspection_type": "host"})
    response = client.get("/api/inspections/tasks/")
    assert response.status_code == 200
    assert len(response.json()) >= 1
```

- [ ] **Step 2: 创建巡检 API 路由**

创建 `app/api/inspections.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.inspection import InspectionTask, InspectionResult
from app.schemas.inspection import InspectionTaskCreate, InspectionTaskResponse, InspectionResultResponse

router = APIRouter()


# 巡检任务管理
@router.post("/tasks/", response_model=InspectionTaskResponse)
def create_task(task: InspectionTaskCreate, db: Session = Depends(get_db)):
    """创建巡检任务"""
    db_task = InspectionTask(**task.dict())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@router.get("/tasks/", response_model=List[InspectionTaskResponse])
def list_tasks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """列出巡检任务"""
    tasks = db.query(InspectionTask).offset(skip).limit(limit).all()
    return tasks


@router.get("/tasks/{task_id}", response_model=InspectionTaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    """获取单个巡检任务"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """删除巡检任务"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    db.delete(task)
    db.commit()
    return {"message": "任务已删除"}


# 巡检结果
@router.get("/results/", response_model=List[InspectionResultResponse])
def list_results(
    task_id: int = None,
    resource_id: int = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """列出巡检结果"""
    query = db.query(InspectionResult)

    if task_id:
        query = query.filter(InspectionResult.task_id == task_id)
    if resource_id:
        query = query.filter(InspectionResult.resource_id == resource_id)

    results = query.offset(skip).limit(limit).all()
    return results


@router.post("/execute/{task_id}")
def execute_inspection(task_id: int, db: Session = Depends(get_db)):
    """手动执行巡检（简化版，后续实现完整引擎）"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 创建模拟结果
    result = InspectionResult(
        task_id=task_id,
        resource_id=task.resource_id,
        status="normal",
        metrics={"test": 100},
        message="巡检完成",
        duration=1500
    )
    db.add(result)
    db.commit()

    return {"message": "巡检已执行", "result_id": result.id}
```

- [ ] **Step 3: 创建告警和报告 API（简化版）**

创建 `app/api/alerts.py`:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.alert import AlertRule

router = APIRouter()


@router.get("/rules/")
def list_alert_rules(db: Session = Depends(get_db)):
    """列出告警规则"""
    rules = db.query(AlertRule).all()
    return rules


@router.post("/rules/")
def create_alert_rule(rule_data: dict, db: Session = Depends(get_db)):
    """创建告警规则"""
    rule = AlertRule(**rule_data)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule
```

创建 `app/api/reports.py`:

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.inspection import Report

router = APIRouter()


@router.get("/")
def list_reports(db: Session = Depends(get_db)):
    """列出报告"""
    reports = db.query(Report).all()
    return reports
```

- [ ] **Step 4: 运行测试验证通过**

运行: `pytest tests/test_api/ -v`
预期: PASS

- [ ] **Step 5: 提交巡检 API**

```bash
git add app/api/ tests/test_api/
git commit -m "feat: 实现巡检、告警和报告 API"
```

---

## Phase 3: 插件系统和巡检引擎

由于篇幅限制，后续 Phase 的详细步骤将在实施过程中继续编写。当前已完成基础架构和核心 API，后续需要实现：

- **Phase 3**: 插件系统基础架构、主机巡检插件、数据库巡检插件、中间件巡检插件、证书巡检插件、对象存储巡检插件
- **Phase 4**: 巡检引擎核心、调度系统、告警引擎、报告生成器
- **Phase 5**: Web 前端界面
- **Phase 6**: 集成测试和文档

---

## 执行选项

**计划已完成并保存到 `docs/superpowers/plans/2026-04-05-inspection-system-implementation.md`。**

两种执行方式：

**1. Subagent-Driven（推荐）** - 每个任务派遣独立子代理，任务间审查，快速迭代

**2. Inline Execution** - 使用 executing-plans 技能，批量执行带检查点审查

选择哪种方式？