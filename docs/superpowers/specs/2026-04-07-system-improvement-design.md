# 系统完善设计文档

## Context

本文档针对用户反馈的14项系统改进建议进行设计,涵盖Bug修复、UI调整、功能增强和新功能实现。采用"先基础再扩展"的实施策略,确保系统稳定性。

**改进来源:** `docs/user/system-error.md`

**用户关键决策:**
- SSH密钥存储方式: 存储文件路径(从数据字典获取)
- 监控系统对接: 企业自建系统(伙伴接口灵活配置)
- 告警级别设计: 同一规则支持多级别阈值
- 巡检资源配置: 勾选资源列表方式

---

## 第一阶段:基础修复与功能增强

### 1. Bug修复

#### 问题7:编辑后页面未正确刷新

**影响文件:** `frontend/src/views/Resources.vue`

**修复方案:**
- handleSave方法中确保`await loadResources()`在弹窗关闭后执行
- 添加loading状态确保数据加载完成后再关闭弹窗

#### 问题12:编辑任务时所属系统数据丢失

**影响文件:** `frontend/src/views/Inspections.vue`

**修复方案:**
- showDialog方法中,编辑时先调用`await onSystemChange(task.system_id)`
- 等环境列表加载完成后,再设置`form.environment_id = task.environment_id`

### 2. 资源模型增强

#### 新增字段

| 字段 | 类型 | 必填条件 | 说明 |
|------|------|----------|------|
| `business_use` | String(100) | 所有资源 | 业务用途 |
| `hostname` | String(100) | 主机类型 | 主机名 |

**修改文件:**
- `app/models/resource.py` - 添加字段定义
- `app/schemas/resource.py` - 更新Create/Update/Response schema
- `app/api/resources.py` - 处理新字段逻辑
- `frontend/src/views/Resources.vue` - 表单添加输入框

### 3. 资源类型差异化表单

**当前问题:** 切换资源类型时仍显示主机地址和端口

**修复方案:** 优化条件渲染逻辑

| 类型 | 显示字段 |
|------|----------|
| 主机 | business_use, name, hostname, host, port, SSH认证 |
| 数据库 | business_use, name, host, port, database_name, db_type, 数据库认证 |
| 中间件 | business_use, name, host, port, middleware_type, 中间件认证 |

**影响文件:** `frontend/src/views/Resources.vue`

---

## UI调整

### 问题1:首页概览

**环境总数修正:**
- `frontend/src/views/Dashboard.vue` loadStats方法
- `getEnvironments()`不传systemId,获取所有环境数量

**快捷操作对齐:**
- CSS调整:`.quick-action-btn`确保flex居中
- 图标和文字垂直对齐

### 问题3:状态栏过滤展示

**影响文件:** `frontend/src/views/Results.vue`

**方案:**
- 状态筛选改为多选模式(`el-select multiple`)
- 使用`collapse-tags`展示已选状态名称

### 问题4和9:系统筛选与铃铛

**系统筛选优化:**
- 首页保持右上角筛选(影响统计数据)
- 其他页面移除`Layout.vue`中的系统筛选下拉框
- 页面内已有系统筛选(Resources、Inspections等)

**移除铃铛通知:**
- `frontend/src/components/Layout.vue`移除alert-badge组件
- 移除loadAlertCount方法和alertCount变量

### 问题13:重复标题

**方案:**
- 移除各页面内部的`.page-header`中的`.page-title`
- 统一使用`Layout.vue`头部的pageTitle(从路由meta获取)

**影响页面:** Dashboard, Resources, Inspections, Results, Reports, AlertRules

---

## 第二阶段:新功能实现

### 数据字典功能

#### 数据模型

```python
# app/models/dictionary.py
class Dictionary(Base):
    __tablename__ = "dictionaries"

    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(String(500))
    description = Column(String(500))
    category = Column(String(50))  # ssh/database/monitor/general
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
```

#### API端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/dictionaries/` | 列表(支持category筛选) |
| POST | `/api/dictionaries/` | 创建 |
| PUT | `/api/dictionaries/{id}` | 更新 |
| DELETE | `/api/dictionaries/{id}` | 删除 |

#### 前端页面

- 新建`frontend/src/views/Dictionaries.vue`
- 新建`frontend/src/api/dictionaries.js`
- 菜单添加"数据字典"项(Settings之前)

#### 预置数据

| Key | Value | Category | Description |
|-----|-------|----------|-------------|
| `ssh_key_path` | `/etc/ssh/keys/id_rsa` | ssh | SSH私钥统一路径 |

---

### 伙伴接口功能

#### 数据模型

```python
# app/models/integration.py
class Integration(Base):
    __tablename__ = "integrations"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50))  # monitor/api/custom
    base_url = Column(String(255))
    auth_type = Column(String(20))  # none/basic/token/api_key/oauth2
    auth_config = Column(JSON)  # 认证配置详情
    headers = Column(JSON)  # 自定义请求头
    timeout = Column(Integer, default=30)
    enabled = Column(Boolean, default=True)
    description = Column(String(500))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
```

#### auth_config格式示例

```json
// Basic Auth
{"username": "admin", "password": "xxx"}

// Bearer Token
{"token": "xxx"}

// API Key
{"key_name": "X-API-Key", "key_value": "xxx"}

// OAuth2
{"client_id": "xxx", "client_secret": "xxx", "token_url": "xxx"}
```

#### API端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/integrations/` | 列表 |
| POST | `/api/integrations/` | 创建 |
| PUT | `/api/integrations/{id}` | 更新 |
| DELETE | `/api/integrations/{id}` | 删除 |
| POST | `/api/integrations/{id}/test` | 测试连接 |

#### 前端页面

- 新建`frontend/src/views/Integrations.vue`
- 新建`frontend/src/api/integrations.js`
- 菜单添加"伙伴接口"项

---

### 巡检资源配置

#### 数据模型

```python
# app/models/inspection.py
class InspectionTaskResource(Base):
    """巡检任务-资源关联表"""
    __tablename__ = "inspection_task_resources"

    id = Column(Integer, primary_key=True)
    task_id = Column(Integer, ForeignKey("inspection_tasks.id"), nullable=False)
    resource_id = Column(Integer, ForeignKey("resources.id"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    task = relationship("InspectionTask", backref="task_resources")
    resource = relationship("Resource")
```

#### API端点调整

| 方法 | 路径 | 调整 |
|------|------|------|
| POST | `/api/inspections/` | 传入resource_ids数组 |
| PUT | `/api/inspections/{id}` | 更新resource_ids |
| GET | `/api/inspections/{id}/resources` | 新增:获取关联资源列表 |

#### 前端调整

- `frontend/src/views/Inspections.vue`添加资源选择组件
- 使用`el-transfer`穿梭框选择资源
- 显示已选资源数量

---

### 多级别告警规则

#### 数据模型

```python
# app/models/alert.py
class AlertThreshold(Base):
    """告警阈值配置表"""
    __tablename__ = "alert_thresholds"

    id = Column(Integer, primary_key=True)
    rule_id = Column(Integer, ForeignKey("alert_rules.id"), nullable=False)
    min_value = Column(Float, nullable=False)
    max_value = Column(Float)  # null表示无上限
    level = Column(String(20), nullable=False)  # warning/critical
    message_template = Column(String(200))  # 告警消息模板
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    rule = relationship("AlertRule", backref="thresholds")
```

#### AlertRule模型调整

```python
# 移除原有的threshold和level字段
# 改为通过thresholds关联表管理多级别
```

#### API端点调整

| 方法 | 路径 | 调整 |
|------|------|------|
| POST | `/api/alerts/rules/` | 传入thresholds数组 |
| PUT | `/api/alerts/rules/{id}` | 更新thresholds |
| GET | `/api/alerts/rules/{id}/thresholds` | 新增:获取阈值列表 |

#### 前端调整

- `frontend/src/views/AlertRules.vue`添加阈值配置区域
- 动态添加/删除阈值级别
- 表格显示规则及其所有阈值级别

---

### SSH密钥集成

#### 实现逻辑

```python
# app/core/inspector.py 或 app/connectors/ssh_connector.py

def get_ssh_credentials(resource: Resource, db: Session) -> dict:
    """获取SSH认证信息"""
    creds = resource.credentials or {}

    if creds.get('auth_type') == 'ssh_key':
        # 从数据字典获取统一私钥路径
        dict_entry = db.query(Dictionary).filter(
            Dictionary.key == 'ssh_key_path',
            Dictionary.enabled == True
        ).first()

        key_path = dict_entry.value if dict_entry else None

        return {
            'username': creds.get('username'),
            'key_file': key_path,
            'key_passphrase': creds.get('key_passphrase')
        }
    else:
        # 密码认证
        return {
            'username': creds.get('username'),
            'password': creds.get('password')
        }
```

#### 前端认证表单调整

- 主机资源认证方式:密码认证/SSH密钥(统一路径)
- SSH密钥方式不再要求输入私钥内容,仅输入用户名
- 用户需先在数据字典配置`ssh_key_path`

---

### 监控指标配置

#### 数据模型

```python
# app/models/integration.py
class IntegrationMetric(Base):
    """集成系统指标配置"""
    __tablename__ = "integration_metrics"

    id = Column(Integer, primary_key=True)
    integration_id = Column(Integer, ForeignKey("integrations.id"))
    name = Column(String(100))  # cpu_usage, memory_usage...
    endpoint = Column(String(255))  # /api/metrics/cpu
    method = Column(String(10), default='GET')
    unit = Column(String(20))  # %, MB, ms
    description = Column(String(500))
    enabled = Column(Boolean, default=True)
```

```python
# app/models/resource.py 添加关联
class ResourceMetricConfig(Base):
    """资源监控指标配置"""
    __tablename__ = "resource_metric_configs"

    id = Column(Integer, primary_key=True)
    resource_id = Column(Integer, ForeignKey("resources.id"))
    integration_id = Column(Integer, ForeignKey("integrations.id"))
    metric_name = Column(String(100))
    custom_endpoint = Column(String(255))  # 可覆盖默认endpoint
    enabled = Column(Boolean, default=True)
```

#### 前端调整

- 资源详情页添加"监控配置"标签页
- 选择关联的监控系统
- 配置需要采集的指标

---

## 实施顺序

### 第一阶段(基础修复)

1. Bug修复(问题7、12)
2. 资源模型增强(问题2、11)
3. UI调整(问题1、3、4、9、13)

### 第二阶段(功能扩展)

4. 数据字典功能(问题8)
5. 伙伴接口功能(问题5、8)
6. SSH密钥集成(问题10)
7. 巡检资源配置(问题6)
8. 多级别告警(问题14)
9. 监控指标配置(问题5)

---

## 验证方案

### Bug修复验证
- 编辑资源后刷新页面,数据正确显示
- 编辑巡检任务,系统环境数据正确保留

### UI验证
- 首页环境总数正确
- 快捷操作图标文字对齐
- 各页面无重复标题
- 状态筛选显示已选名称

### 功能验证
- 数据字典创建、读取、更新、删除正常
- 伙伴接口配置保存、连接测试正常
- SSH连接使用数据字典配置的密钥路径
- 巡检任务可选择多个资源
- 告警规则可配置多级别阈值

### 测试文件
- `tests/test_api/test_dictionaries.py`
- `tests/test_api/test_integrations.py`
- `tests/test_models/test_alert_threshold.py`

---

## 文件清单

### 新增文件

| 类型 | 路径 |
|------|------|
| Model | `app/models/dictionary.py` |
| Model | `app/models/integration.py` |
| Schema | `app/schemas/dictionary.py` |
| Schema | `app/schemas/integration.py` |
| API | `app/api/dictionaries.py` |
| API | `app/api/integrations.py` |
| Vue | `frontend/src/views/Dictionaries.vue` |
| Vue | `frontend/src/views/Integrations.vue` |
| API JS | `frontend/src/api/dictionaries.js` |
| API JS | `frontend/src/api/integrations.js` |
| Test | `tests/test_api/test_dictionaries.py` |
| Test | `tests/test_api/test_integrations.py` |

### 修改文件

| 文件 | 修改内容 |
|------|----------|
| `app/models/resource.py` | 添加business_use、hostname字段 |
| `app/models/inspection.py` | 添加InspectionTaskResource模型 |
| `app/models/alert.py` | 添加AlertThreshold模型,调整AlertRule |
| `app/schemas/resource.py` | 添加新字段schema |
| `app/schemas/inspection.py` | 添加resource_ids |
| `app/schemas/alert.py` | 添加thresholds schema |
| `app/api/resources.py` | 处理新字段 |
| `app/api/inspections.py` | 处理资源关联 |
| `app/api/alerts.py` | 处理多级别阈值 |
| `app/main.py` | 注册新路由 |
| `frontend/src/views/Dashboard.vue` | 环境统计修正,移除page-title |
| `frontend/src/views/Resources.vue` | 表单字段调整,移除page-title |
| `frontend/src/views/Inspections.vue` | Bug修复,资源选择,移除page-title |
| `frontend/src/views/Results.vue` | 状态筛选调整,移除page-title |
| `frontend/src/views/Reports.vue` | 移除page-title |
| `frontend/src/views/AlertRules.vue` | 多级别配置,移除page-title |
| `frontend/src/components/Layout.vue` | 移除铃铛,调整系统筛选 |
| `frontend/src/router/index.js` | 添加新路由 |