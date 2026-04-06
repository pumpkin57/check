---
title: 资源巡检系统设计规格
date: 2026-04-05
status: draft
---

# 资源巡检系统设计规格

## Context

用户需要一个资源巡检系统，用于对主机、磁盘、数据库、中间件、证书、对象存储等资源进行巡检。系统需支持定期自动巡检和按需手动巡检，通过Web界面查看巡检报告，报告中异常数据需标红/标黄展示，并按系统/环境维度组织数据和展示。

## 1. 系统架构

### 技术选型

| 层面 | 技术 | 说明 |
|------|------|------|
| 后端框架 | FastAPI | 现代异步框架，自动生成API文档 |
| 数据库 | SQLite | 轻量免运维，适配中等规模(10-50台) |
| 定时任务 | APScheduler | 轻量调度器，单进程运行 |
| 前端 | Vue.js 或模板渲染 | Web界面 |

### 架构图

```
┌─────────────────────────────────────────────────────────┐
│                      Web 前端                            │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                    FastAPI 后端                          │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐       │
│  │  API 路由   │ │  巡检引擎   │ │  报告生成   │       │
│  └─────────────┘ └─────────────┘ └─────────────┘       │
│  ┌─────────────┐ ┌─────────────┐                       │
│  │  调度器     │ │  插件加载器 │                       │
│  │(APScheduler)│ │             │                       │
│  └─────────────┘ └─────────────┘                       │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                    SQLite 数据库                         │
└─────────────────────────────────────────────────────────┘
```

## 2. 核心模块

### 2.1 资源管理模块
- 资源注册：添加需要巡检的主机、数据库、中间件等
- 资源分类：主机、磁盘、数据库、中间件、证书、对象存储
- 系统环境归属：资源归属于特定系统和环境
- 连接配置：存储各类资源的连接信息（加密存储敏感信息）

### 2.2 巡检引擎模块
- 巡检任务管理：创建、编辑、删除巡检任务
- 巡检执行器：根据资源类型调用对应的巡检插件
- 结果收集：统一收集巡检结果，标准化输出

### 2.3 调度模块
- 定时调度：Cron 表达式配置巡检周期
- 手动触发：支持立即执行巡检
- 任务状态：跟踪任务执行状态、历史记录

### 2.4 报告模块
- 报告生成：汇总巡检结果生成报告
- 异常标识：超出阈值的数据标红(Critical)/标黄(Warning)
- 报告摘要：开头总结异常项列表
- 报告导出：支持导出 PDF/HTML 格式

## 3. 数据模型

### 3.1 配置/资源类表（含 enabled 字段）

```sql
-- 系统表
CREATE TABLE systems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 环境表
CREATE TABLE environments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 资源表
CREATE TABLE resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(50) NOT NULL,  -- host/database/middleware/certificate/storage
    host VARCHAR(255),
    port INTEGER,
    credentials TEXT,  -- JSON, 加密存储
    tags TEXT,  -- JSON
    system_id INTEGER REFERENCES systems(id),
    environment_id INTEGER REFERENCES environments(id),
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 巡检任务表
CREATE TABLE inspection_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    resource_id INTEGER REFERENCES resources(id),
    inspection_type VARCHAR(50),
    schedule VARCHAR(100),  -- Cron 表达式
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 告警规则表
CREATE TABLE alert_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50),
    metric_name VARCHAR(100),
    operator VARCHAR(10),  -- >/</>=/<=/==/!=
    threshold DECIMAL(10,2),
    level VARCHAR(20),  -- warning/critical
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 巡检项配置表
CREATE TABLE inspection_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50),
    check_script TEXT,
    description VARCHAR(500),
    default_threshold TEXT,  -- JSON
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 系统配置表
CREATE TABLE system_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key VARCHAR(100) NOT NULL UNIQUE,
    value TEXT,
    description VARCHAR(500),
    enabled BOOLEAN DEFAULT TRUE,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3.2 历史记录类表（不含 enabled）

```sql
-- 巡检结果表
CREATE TABLE inspection_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER REFERENCES inspection_tasks(id),
    resource_id INTEGER REFERENCES resources(id),
    status VARCHAR(20),  -- normal/warning/critical
    metrics TEXT,  -- JSON
    message TEXT,
    executed_at TIMESTAMP,
    duration INTEGER  -- 执行耗时(ms)
);

-- 告警记录表
CREATE TABLE alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    result_id INTEGER REFERENCES inspection_results(id),
    level VARCHAR(20),
    content TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 报告表
CREATE TABLE reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(200),
    system_id INTEGER REFERENCES systems(id),
    environment_id INTEGER REFERENCES environments(id),
    date DATE,
    summary TEXT,  -- JSON
    content TEXT,  -- JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 操作日志表
CREATE TABLE operation_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user VARCHAR(100),
    action VARCHAR(50),  -- create/update/delete/execute
    resource_type VARCHAR(50),
    resource_id INTEGER,
    detail TEXT,  -- JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 4. 内置巡检项

### 4.1 主机巡检

| 检查项 | 指标 | 说明 |
|--------|------|------|
| CPU使用率 | cpu_usage | 超过阈值告警 |
| 内存使用率 | memory_usage | 超过阈值告警 |
| 磁盘使用率 | disk_usage | 各分区使用率 |
| 系统负载 | load_avg | 1/5/15分钟负载 |
| 网络连接数 | net_connections | TCP连接数 |
| 进程状态 | process_status | 关键进程存活检查 |

### 4.2 磁盘巡检

| 检查项 | 指标 | 说明 |
|--------|------|------|
| 空间使用率 | space_usage | 分区空间使用 |
| inode使用率 | inode_usage | inode使用情况 |
| IO等待 | io_wait | IO等待时间 |
| 读写速率 | read_write_rate | 磁盘读写速率 |

### 4.3 数据库巡检（MySQL/PostgreSQL）

| 检查项 | 指标 | 说明 |
|--------|------|------|
| 连接数 | connections | 当前连接数/最大连接数 |
| 查询性能 | query_time | 慢查询统计 |
| 表空间 | tablespace | 表空间使用率 |
| 主从状态 | replication | 主从同步状态 |
| 锁等待 | lock_wait | 锁等待情况 |

### 4.4 中间件巡检（Redis/Nginx/Tomcat等）

| 检查项 | 指标 | 说明 |
|--------|------|------|
| 服务存活 | service_alive | 进程/端口存活 |
| 内存使用 | memory | 内存占用情况 |
| 连接数 | connections | 当前连接状态 |
| 响应时间 | response_time | 服务响应延迟 |

### 4.5 证书巡检

| 检查项 | 指标 | 说明 |
|--------|------|------|
| 有效期 | expiry_days | 剩余有效天数 |
| 证书链 | cert_chain | 证书链完整性 |
| 域名匹配 | domain_match | 证书域名匹配 |

### 4.6 对象存储巡检

| 检查项 | 指标 | 说明 |
|--------|------|------|
| 存储容量 | storage_usage | 存储空间使用 |
| 对象数量 | object_count | 存储对象数量 |
| 访问权限 | access_permission | Bucket权限检查 |

## 5. 异常展示机制

### 5.1 报告中的异常标识

- **标红**：超出阈值范围，状态为 Critical
- **标黄**：超出阈值范围，状态为 Warning
- **正常**：标绿或在合理范围内显示

### 5.2 报告结构

```
1. 报告摘要（开头）
   ├── 总体健康度评分
   ├── 异常项统计
   │   ├── Critical 数量及列表
   │   ├── Warning 数量及列表
   └── 建议：需要优先处理的问题

2. 各资源巡检详情
   ├── 主机巡检结果（表格+颜色标识）
   ├── 数据库巡检结果
   ├── 中间件巡检结果
   ├── 证书巡检结果
   └── 对象存储巡检结果

3. 历史趋势对比（可选）
   └── 关键指标趋势图
```

### 5.3 正常/异常判定逻辑

- 系统：该系统下所有环境、资源的最近巡检均正常 → 正常系统
- 环境：该环境下所有资源的最近巡检均正常 → 正常环境
- 资源：最近一次巡检结果无异常项 → 正常资源

## 6. Web界面

### 6.1 首页概览

统计卡片展示：
- 总系统数、正常系统数、异常系统数
- 总环境数、正常环境数、异常环境数
- 总资源数、正常资源数、异常资源数

系统/环境选择器，快捷操作入口。

### 6.2 页面结构

| 页面 | 功能 |
|------|------|
| 首页 | 系统概览、统计卡片、快捷操作 |
| 资源管理 | 按系统/环境筛选、添加/编辑/删除资源 |
| 巡检管理 | 任务列表、创建任务、手动巡检 |
| 巡检结果 | 结果列表、结果详情 |
| 报告中心 | 按系统/环境筛选、查看/导出报告 |
| 规则配置 | 告警规则、巡检项管理 |
| 系统管理 | 系统列表、环境列表、系统配置、操作日志 |

## 7. 扩展性设计

### 7.1 插件系统架构

```
inspection_plugins/
├── base.py          # 插件基类接口
├── host/            # 主机巡检插件
├── database/        # 数据库巡检插件
│   ├── mysql.py
│   └── postgresql.py
├── middleware/      # 中间件巡检插件
│   ├── redis.py
│   └── nginx.py
├── certificate/     # 证书巡检插件
│   └── ssl_cert.py
├── storage/         # 存储巡检插件
│   └── s3.py
└── custom/          # 用户自定义插件目录
```

### 7.2 插件接口

```python
class InspectionPlugin:
    name: str           # 插件名称
    resource_type: str  # 适用资源类型
    version: str        # 版本号

    def check(self, resource) -> InspectionResult:
        """执行巡检，返回结果"""
        pass

    def get_metrics(self) -> List[str]:
        """返回该插件采集的指标列表"""
        pass
```

### 7.3 扩展方式

1. 内置插件放在 `inspection_plugins/` 对应目录
2. 自定义插件放在 `custom/` 目录，系统自动加载
3. 插件可通过配置文件注册新的巡检项

## 8. 验证方案

### 8.1 功能测试

- 添加系统、环境、资源
- 创建定时巡检任务，验证自动执行
- 手动触发巡检，验证即时执行
- 查看巡检结果，验证数据正确性
- 生成报告，验证异常标识显示
- 导出报告，验证格式正确

### 8.2 集成测试

- 添加真实主机资源，执行巡检
- 添加数据库资源，执行巡检
- 验证跨资源类型巡检
- 验证系统/环境维度筛选

### 8.3 运行方式

```bash
# 启动服务
uvicorn app.main:app --reload

# 访问界面
http://localhost:8000
```