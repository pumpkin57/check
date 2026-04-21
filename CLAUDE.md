# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

资源巡检系统 - 用于对主机、数据库、中间件等资源进行定期/手动巡检，生成报告并管理告警规则。

## 常用命令

### 后端
```bash
# 安装依赖
source .venv/bin/activate && pip install -r requirements.txt

# 启动开发服务器
source .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 运行测试
source .venv/bin/activate && pytest

# 运行单个测试文件
source .venv/bin/activate && pytest tests/test_api/test_systems.py -v
```

### 前端
```bash
cd frontend

# 安装依赖
npm install

# 开发模式
npm run dev

# 构建生产版本
npm run build
```

## 架构概览

```
┌─────────────────────────────────────────────┐
│  Frontend (Vue 3 + Vite + Element Plus)      │
│  - Pinia stores for state management         │
│  - Vue Router for SPA routing                │
└─────────────────────────────────────────────┘
                    │ HTTP/REST
                    ▼
┌─────────────────────────────────────────────┐
│  Backend (FastAPI)                           │
│  - app/api/      API routes                  │
│  - app/core/     inspector, scheduler,       │
│                  alert_engine, report_gen    │
│  - app/models/   SQLAlchemy ORM models       │
│  - app/schemas/  Pydantic schemas            │
│  - app/plugins/  Inspection plugin system    │
│  - app/connectors/ SSH connector             │
│  - app/utils/    SSH key utilities           │
└─────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────┐
│  SQLite (inspection.db)                      │
└─────────────────────────────────────────────┘
```

## 关键模块说明

### 后端结构
- **API层** (`app/api/`): RESTful API路由，每个资源一个文件
- **核心层** (`app/core/`):
  - `inspector.py`: 巡检执行引擎，调用插件执行巡检
  - `scheduler.py`: APScheduler调度器，管理定时任务
  - `alert_engine.py`: 告警规则引擎
  - `report_generator.py`: 报告生成器
- **插件系统** (`app/plugins/`): 可扩展的巡检插件架构
  - `base.py`: 插件基类定义
  - `manager.py`: 插件管理器
  - `builtin/`: 内置插件实现
- **连接器** (`app/connectors/`): SSH等连接器实现

### 前端结构
- `views/`: 页面组件（Dashboard, Resources, Inspections等）
- `stores/`: Pinia状态管理（system, pageActions）
- `api/`: API调用函数
- `components/`: 共享组件（Layout, StatusBadge）

### 数据库
- SQLite数据库文件: `inspection.db`
- 模型在 `app/models/` 中定义，需要在 `__init__.py` 中导入才能创建表

## 重要约定

### API路由
- 路由必须以 `/` 结尾（如 `/api/resources/`）
- 前端API调用路径需匹配后端路由格式

### 前端页面操作按钮
- 使用 `usePageActionsStore` 统一管理页面级操作按钮
- 按钮显示在 Layout 头部右侧
- 页面 `onMounted` 注册按钮，`onUnmounted` 清空

### 数据库变更
- 新增模型字段后，需要手动执行 ALTER TABLE 或重建数据库
- 新增模型需要在 `app/models/__init__.py` 中导入

## 技术栈

| 层面 | 技术 |
|------|------|
| 后端 | FastAPI, SQLAlchemy, APScheduler, Paramiko |
| 数据库 | SQLite (aiosqlite) |
| 前端 | Vue 3, Vite, Element Plus, Pinia, Vue Router, Axios |
| 测试 | pytest, pytest-asyncio, httpx |