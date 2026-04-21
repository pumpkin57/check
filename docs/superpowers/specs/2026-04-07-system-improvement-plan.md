# 系统改进实施计划

**基于:** `docs/superpowers/specs/2026-04-07-system-improvement-design.md`
**创建日期:** 2026-04-07
**状态:** 待执行

---

## 任务概览

| 阶段 | 任务数 | 预估工作量 |
|------|--------|------------|
| Phase 1: Bug修复 | 3 | 2.5h |
| Phase 2: 资源模型增强 | 3 | 4h |
| Phase 3: UI调整 | 5 | 3h |
| Phase 3.1: 数据字典改名与调整 | 2 | 1.5h |
| Phase 3.2: 伙伴接口调整 | 2 | 1.5h |
| Phase 3.3: 巡检管理改进 | 3 | 2.5h |
| Phase 3.4: 巡检结果改造 | 3 | 3h |
| Phase 3.5: 告警阈值UI重设计 | 1 | 2h |
| Phase 3.6: 首页与系统筛选 | 3 | 1.5h |
| Phase 4: 数据字典功能 | 4 | 4h |
| Phase 5: 伙伴接口功能 | 4 | 5h |
| Phase 6: SSH密钥集成 | 2 | 2h |
| Phase 7: 巡检资源配置 | 3 | 3h |
| Phase 8: 多级别告警规则 | 4 | 4h |
| Phase 9: 监控指标配置 | 3 | 4h |
| **总计** | **40** | **33.5h** |

---

## Phase 1: Bug修复 [优先级: P0]

### T001: 修复资源编辑后页面未正确刷新

**来源:** 问题7
**优先级:** P0 (阻塞用户操作)
**预估:** 1h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
修复 `frontend/src/views/Resources.vue` 中编辑资源后页面数据不刷新的问题。

**实施步骤:**
1. 定位 `handleSave` 方法
2. 确保在弹窗关闭前执行 `await loadResources()`
3. 添加 loading 状态管理
4. 测试验证

**影响文件:**
- `frontend/src/views/Resources.vue`

**验证标准:**
- [ ] 编辑资源后，列表数据立即刷新显示新值
- [ ] 无需手动刷新页面

---

### T002: 修复编辑巡检任务时所属系统数据丢失

**来源:** 问题12
**优先级:** P0 (阻塞用户操作)
**预估:** 1h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
修复 `frontend/src/views/Inspections.vue` 中编辑任务时系统选择丢失的问题。

**实施步骤:**
1. 定位 `showDialog` 方法中的编辑逻辑
2. 编辑时先调用 `await onSystemChange(task.system_id)`
3. 等环境列表加载完成后再设置 `form.environment_id`
4. 测试验证

**影响文件:**
- `frontend/src/views/Inspections.vue`

**验证标准:**
- [ ] 编辑任务时，所属系统正确显示
- [ ] 所属环境下拉框正确显示对应系统的环境列表

---

## Phase 2: 资源模型增强 [优先级: P1]

### T003: 添加资源业务用途字段

**来源:** 问题11
**优先级:** P1 (功能缺失)
**预估:** 1.5h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
为所有资源类型添加 `business_use` 业务用途字段，必填，放在表单最前面。

**实施步骤:**
1. `app/models/resource.py` - 添加 `business_use = Column(String(100), nullable=False)`
2. `app/schemas/resource.py` - 更新 Create/Update/Response schema
3. `app/api/resources.py` - 处理新字段验证逻辑
4. `frontend/src/views/Resources.vue` - 表单添加输入框(第一个字段)
5. 数据库迁移
6. 测试验证

**影响文件:**
- `app/models/resource.py`
- `app/schemas/resource.py`
- `app/api/resources.py`
- `frontend/src/views/Resources.vue`

**验证标准:**
- [ ] 创建资源时必须填写业务用途
- [ ] 业务用途字段在表单第一个位置显示
- [ ] 资源详情中显示业务用途

---

### T004: 添加主机资源主机名字段

**来源:** 问题11
**优先级:** P1 (功能缺失)
**预估:** 1h
**依赖:** T003
**状态:** ⏳ Pending

**任务描述:**
为主机类型资源添加 `hostname` 主机名字段，必填。

**实施步骤:**
1. `app/models/resource.py` - 添加 `hostname = Column(String(100))`
2. `app/schemas/resource.py` - 添加字段(仅主机类型必填)
3. `frontend/src/views/Resources.vue` - 条件渲染主机名输入框
4. 数据库迁移
5. 测试验证

**影响文件:**
- `app/models/resource.py`
- `app/schemas/resource.py`
- `frontend/src/views/Resources.vue`

**验证标准:**
- [ ] 主机资源必须填写主机名
- [ ] 其他资源类型不显示主机名字段
- [ ] 主机名正确存储和显示

---

### T005: 添加资源备注字段

**来源:** 问题2
**优先级:** P1 (功能缺失)
**预估:** 1h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
为资源添加 `notes` 备注字段，非必填。

**实施步骤:**
1. `app/models/resource.py` - 添加 `notes = Column(String(500))`
2. `app/schemas/resource.py` - 添加字段schema
3. `frontend/src/views/Resources.vue` - 添加备注输入框
4. 数据库迁移
5. 测试验证

**影响文件:**
- `app/models/resource.py`
- `app/schemas/resource.py`
- `frontend/src/views/Resources.vue`

**验证标准:**
- [ ] 可添加资源备注
- [ ] 备注非必填
- [ ] 备注正确存储和显示

---

## Phase 3: UI调整 [优先级: P1]

### T006: 修复首页环境总数统计

**来源:** 问题1
**优先级:** P1 (数据不准确)
**预估:** 0.5h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
修复 Dashboard 环境总数显示不正确的问题。

**实施步骤:**
1. 定位 `frontend/src/views/Dashboard.vue` 的 `loadStats` 方法
2. `getEnvironments()` 调用时不传 systemId，获取所有环境
3. 测试验证

**影响文件:**
- `frontend/src/views/Dashboard.vue`

**验证标准:**
- [ ] 环境总数显示所有系统的环境总数
- [ ] 不受系统筛选影响

---

### T007: 首页快捷操作对齐调整

**来源:** 问题1
**优先级:** P1 (UI体验)
**预估:** 0.5h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
调整快捷操作按钮，使图标和文字在同一水平线上。

**实施步骤:**
1. 定位快捷操作按钮 CSS
2. 添加 `.quick-action-btn` flex 居中样式
3. 确保 icon 和 text 垂直对齐
4. 测试验证

**影响文件:**
- `frontend/src/views/Dashboard.vue`

**验证标准:**
- [ ] 快捷操作图标与文字垂直对齐
- [ ] 各按钮高度一致

---

### T008: 状态栏过滤显示优化

**来源:** 问题3
**优先级:** P1 (UI体验)
**预估:** 0.5h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
修复巡检结果页面状态筛选后已选状态名称不完全显示的问题。

**实施步骤:**
1. `frontend/src/views/Results.vue` - 状态筛选改为多选模式
2. 使用 `el-select multiple` + `collapse-tags`
3. 显示已选状态完整名称
4. 测试验证

**影响文件:**
- `frontend/src/views/Results.vue`

**验证标准:**
- [ ] 可多选状态过滤
- [ ] 已选状态名称完整显示

---

### T009: 系统筛选与铃铛通知移除

**来源:** 问题4、问题9
**优先级:** P1 (UI优化)
**预估:** 0.5h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
移除 Layout 右上角的铃铛通知；其他页面移除顶部系统筛选（首页保留）。

**实施步骤:**
1. `frontend/src/components/Layout.vue` - 移除 alert-badge 组件
2. 移除 `loadAlertCount` 方法和 `alertCount` 变量
3. 移除 Layout 中的系统筛选下拉框（首页除外）
4. 测试验证

**影响文件:**
- `frontend/src/components/Layout.vue`

**验证标准:**
- [ ] 无铃铛通知显示
- [ ] 首页保留系统筛选
- [ ] 其他页面顶部无系统筛选

---

### T010: 移除页面重复标题

**来源:** 问题13
**优先级:** P1 (UI优化)
**预估:** 1h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
移除各页面内部的重复标题，统一使用 Layout 头部标题。

**实施步骤:**
1. Dashboard.vue - 移除 `.page-header` 中的 `.page-title`
2. Resources.vue - 移除重复标题
3. Inspections.vue - 移除重复标题
4. Results.vue - 移除重复标题
5. Reports.vue - 移除重复标题
6. AlertRules.vue - 移除重复标题
7. 测试验证

**影响文件:**
- `frontend/src/views/Dashboard.vue`
- `frontend/src/views/Resources.vue`
- `frontend/src/views/Inspections.vue`
- `frontend/src/views/Results.vue`
- `frontend/src/views/Reports.vue`
- `frontend/src/views/AlertRules.vue`

**验证标准:**
- [ ] 各页面只有一个标题（顶部）
- [ ] 标题内容正确

---

## Phase 4: 数据字典功能 [优先级: P2]

### T011: 创建数据字典模型

**来源:** 问题8
**优先级:** P2 (新功能)
**预估:** 1h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
创建数据字典数据模型，用于存储配置项。

**实施步骤:**
1. 创建 `app/models/dictionary.py`
2. 定义 Dictionary 模型（id, key, value, description, category, enabled）
3. 数据库迁移
4. 测试验证

**影响文件:**
- `app/models/dictionary.py` (新增)
- `app/main.py`

**验证标准:**
- [ ] 模型正确创建
- [ ] 数据库表正确生成

---

### T012: 创建数据字典API

**来源:** 问题8
**优先级:** P2 (新功能)
**预估:** 1h
**依赖:** T011
**状态:** ⏳ Pending

**任务描述:**
创建数据字典 CRUD API。

**实施步骤:**
1. 创建 `app/schemas/dictionary.py`
2. 创建 `app/api/dictionaries.py`
3. 实现 GET/POST/PUT/DELETE 端点
4. 注册路由到 `app/main.py`
5. 测试验证

**影响文件:**
- `app/schemas/dictionary.py` (新增)
- `app/api/dictionaries.py` (新增)
- `app/main.py`

**验证标准:**
- [ ] API 端点可正常访问
- [ ] CRUD 操作正常

---

### T013: 创建数据字典前端页面

**来源:** 问题8
**优先级:** P2 (新功能)
**预估:** 1.5h
**依赖:** T012
**状态:** ⏳ Pending

**任务描述:**
创建数据字典管理前端页面。

**实施步骤:**
1. 创建 `frontend/src/api/dictionaries.js`
2. 创建 `frontend/src/views/Dictionaries.vue`
3. 实现列表、添加、编辑、删除功能
4. 添加路由配置
5. 添加菜单项
6. 测试验证

**影响文件:**
- `frontend/src/api/dictionaries.js` (新增)
- `frontend/src/views/Dictionaries.vue` (新增)
- `frontend/src/router/index.js`
- `frontend/src/components/Layout.vue`

**验证标准:**
- [ ] 可访问数据字典页面
- [ ] 可添加/编辑/删除字典项
- [ ] 支持分类筛选

---

### T014: 预置SSH密钥路径配置

**来源:** 问题10
**优先级:** P2 (新功能)
**预估:** 0.5h
**依赖:** T013
**状态:** ⏳ Pending

**任务描述:**
预置数据字典默认配置项。

**实施步骤:**
1. 创建初始化脚本或启动时自动插入
2. 预置 `ssh_key_path` 配置项
3. 测试验证

**影响文件:**
- `scripts/init_dictionaries.py` (新增)

**验证标准:**
- [ ] 系统启动后有预置的 SSH 密钥路径配置
- [ ] 可编辑修改

---

## Phase 5: 伙伴接口功能 [优先级: P2]

### T015: 创建伙伴接口模型

**来源:** 问题5、问题8
**优先级:** P2 (新功能)
**预估:** 1h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
创建伙伴接口数据模型，用于存储对接系统配置。

**实施步骤:**
1. 创建 `app/models/integration.py`
2. 定义 Integration 模型（id, name, type, base_url, auth_type, auth_config, headers, timeout, enabled）
3. 数据库迁移
4. 测试验证

**影响文件:**
- `app/models/integration.py` (新增)
- `app/main.py`

**验证标准:**
- [ ] 模型正确创建
- [ ] 数据库表正确生成

---

### T016: 创建伙伴接口API

**来源:** 问题5、问题8
**优先级:** P2 (新功能)
**预估:** 1.5h
**依赖:** T015
**状态:** ⏳ Pending

**任务描述:**
创建伙伴接口 CRUD API 和连接测试功能。

**实施步骤:**
1. 创建 `app/schemas/integration.py`
2. 创建 `app/api/integrations.py`
3. 实现 CRUD 端点
4. 实现 POST `/api/integrations/{id}/test` 测试连接
5. 注册路由
6. 测试验证

**影响文件:**
- `app/schemas/integration.py` (新增)
- `app/api/integrations.py` (新增)
- `app/main.py`

**验证标准:**
- [ ] API 端点可正常访问
- [ ] CRUD 操作正常
- [ ] 连接测试功能正常

---

### T017: 创建伙伴接口前端页面

**来源:** 问题5、问题8
**优先级:** P2 (新功能)
**预估:** 2h
**依赖:** T016
**状态:** ⏳ Pending

**任务描述:**
创建伙伴接口管理前端页面。

**实施步骤:**
1. 创建 `frontend/src/api/integrations.js`
2. 创建 `frontend/src/views/Integrations.vue`
3. 实现列表、添加、编辑、删除、测试连接功能
4. 添加路由配置
5. 添加菜单项
6. 测试验证

**影响文件:**
- `frontend/src/api/integrations.js` (新增)
- `frontend/src/views/Integrations.vue` (新增)
- `frontend/src/router/index.js`
- `frontend/src/components/Layout.vue`

**验证标准:**
- [ ] 可访问伙伴接口页面
- [ ] 可配置对接系统
- [ ] 可测试连接

---

### T018: 编写伙伴接口测试

**来源:** 问题5、问题8
**优先级:** P2 (新功能)
**预估:** 0.5h
**依赖:** T016
**状态:** ⏳ Pending

**任务描述:**
编写伙伴接口 API 测试。

**实施步骤:**
1. 创建 `tests/test_api/test_integrations.py`
2. 编写 CRUD 测试
3. 编写连接测试功能测试
4. 测试验证

**影响文件:**
- `tests/test_api/test_integrations.py` (新增)

**验证标准:**
- [ ] 测试用例覆盖主要功能
- [ ] 测试通过

---

## Phase 6: SSH密钥集成 [优先级: P2]

### T019: 实现SSH认证信息获取逻辑

**来源:** 问题10
**优先级:** P2 (功能集成)
**预估:** 1.5h
**依赖:** T014
**状态:** ⏳ Pending

**任务描述:**
实现从数据字典获取 SSH 私钥路径的逻辑。

**实施步骤:**
1. 在 `app/connectors/ssh_connector.py` 或相关位置添加 `get_ssh_credentials` 函数
2. 从数据字典获取 `ssh_key_path`
3. 返回认证信息字典
4. 测试验证

**影响文件:**
- `app/connectors/ssh_connector.py`
- `app/core/inspector.py`

**验证标准:**
- [ ] SSH 连接使用数据字典配置的密钥路径
- [ ] 认证逻辑正确

---

### T020: 调整前端主机认证表单

**来源:** 问题10
**优先级:** P2 (功能集成)
**预估:** 0.5h
**依赖:** T019
**状态:** ⏳ Pending

**任务描述:**
调整主机资源认证表单，SSH密钥方式仅输入用户名。

**实施步骤:**
1. `frontend/src/views/Resources.vue` - 调整认证表单
2. SSH密钥认证方式不再要求输入私钥内容
3. 提示用户需先配置数据字典
4. 测试验证

**影响文件:**
- `frontend/src/views/Resources.vue`

**验证标准:**
- [ ] SSH密钥认证表单仅显示用户名输入
- [ ] 有配置提示信息

---

## Phase 7: 巡检资源配置 [优先级: P2]

### T021: 创建巡检任务-资源关联模型

**来源:** 问题6
**优先级:** P2 (新功能)
**预估:** 1h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
创建巡检任务与资源的多对多关联表。

**实施步骤:**
1. `app/models/inspection.py` - 添加 `InspectionTaskResource` 模型
2. 数据库迁移
3. 测试验证

**影响文件:**
- `app/models/inspection.py`

**验证标准:**
- [ ] 关联表正确创建
- [ ] 外键关系正确

---

### T022: 调整巡检任务API处理资源关联

**来源:** 问题6
**优先级:** P2 (新功能)
**预估:** 1h
**依赖:** T021
**状态:** ⏳ Pending

**任务描述:**
调整巡检任务 API 支持资源选择。

**实施步骤:**
1. `app/schemas/inspection.py` - 添加 `resource_ids` 字段
2. `app/api/inspections.py` - 创建/更新时处理资源关联
3. 添加 GET `/api/inspections/{id}/resources` 端点
4. 测试验证

**影响文件:**
- `app/schemas/inspection.py`
- `app/api/inspections.py`

**验证标准:**
- [ ] 创建任务时可指定多个资源
- [ ] 更新时可修改资源列表
- [ ] 可查询任务的关联资源

---

### T023: 实现巡检任务资源选择前端

**来源:** 问题6
**优先级:** P2 (新功能)
**预估:** 1h
**依赖:** T022
**状态:** ⏳ Pending

**任务描述:**
在巡检管理页面添加资源选择组件。

**实施步骤:**
1. `frontend/src/views/Inspections.vue` - 添加资源选择区域
2. 使用 `el-transfer` 穿梭框选择资源
3. 显示已选资源数量
4. 测试验证

**影响文件:**
- `frontend/src/views/Inspections.vue`

**验证标准:**
- [ ] 可选择多个资源
- [ ] 显示已选资源数量
- [ ] 保存后关联正确

---

## Phase 8: 多级别告警规则 [优先级: P2]

### T024: 创建告警阈值模型

**来源:** 问题14
**优先级:** P2 (新功能)
**预估:** 1h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
创建告警阈值配置模型，支持同一规则多级别。

**实施步骤:**
1. `app/models/alert.py` - 添加 `AlertThreshold` 模型
2. 调整 `AlertRule` 模型（移除原 threshold/level 字段）
3. 数据库迁移
4. 测试验证

**影响文件:**
- `app/models/alert.py`

**验证标准:**
- [ ] 阈值模型正确创建
- [ ] 与规则关联正确

---

### T025: 调整告警规则API支持多级别

**来源:** 问题14
**优先级:** P2 (新功能)
**预估:** 1h
**依赖:** T024
**状态:** ⏳ Pending

**任务描述:**
调整告警规则 API 支持多级别阈值配置。

**实施步骤:**
1. `app/schemas/alert.py` - 添加 thresholds schema
2. `app/api/alerts.py` - 创建/更新时处理 thresholds 数组
3. 添加 GET `/api/alerts/rules/{id}/thresholds` 端点
4. 测试验证

**影响文件:**
- `app/schemas/alert.py`
- `app/api/alerts.py`

**验证标准:**
- [ ] 可配置多个阈值级别
- [ ] CRUD 操作正常

---

### T026: 实现多级别告警配置前端

**来源:** 问题14
**优先级:** P2 (新功能)
**预估:** 1.5h
**依赖:** T025
**状态:** ⏳ Pending

**任务描述:**
在告警规则页面添加阈值配置区域。

**实施步骤:**
1. `frontend/src/views/AlertRules.vue` - 添加阈值配置区域
2. 动态添加/删除阈值级别
3. 表格显示规则及所有阈值级别
4. 测试验证

**影响文件:**
- `frontend/src/views/AlertRules.vue`

**验证标准:**
- [ ] 可添加多个阈值级别
- [ ] 可删除阈值级别
- [ ] 表格正确显示所有阈值

---

### T027: 编写多级别告警测试

**来源:** 问题14
**优先级:** P2 (新功能)
**预估:** 0.5h
**依赖:** T025
**状态:** ⏳ Pending

**任务描述:**
编写多级别告警模型和 API 测试。

**实施步骤:**
1. 创建 `tests/test_models/test_alert_threshold.py`
2. 编写阈值 CRUD 测试
3. 测试验证

**影响文件:**
- `tests/test_models/test_alert_threshold.py` (新增)

**验证标准:**
- [ ] 测试用例覆盖主要功能
- [ ] 测试通过

---

## Phase 9: 监控指标配置 [优先级: P3]

### T028: 创建监控指标模型

**来源:** 问题5
**优先级:** P3 (扩展功能)
**预估:** 1h
**依赖:** T015
**状态:** ⏳ Pending

**任务描述:**
创建集成系统指标配置模型。

**实施步骤:**
1. `app/models/integration.py` - 添加 `IntegrationMetric` 模型
2. `app/models/resource.py` - 添加 `ResourceMetricConfig` 模型
3. 数据库迁移
4. 测试验证

**影响文件:**
- `app/models/integration.py`
- `app/models/resource.py`

**验证标准:**
- [ ] 模型正确创建
- [ ] 关联关系正确

---

### T029: 创建监控指标API

**来源:** 问题5
**优先级:** P3 (扩展功能)
**预估:** 1.5h
**依赖:** T028
**状态:** ⏳ Pending

**任务描述:**
创建监控指标配置 API。

**实施步骤:**
1. `app/schemas/integration.py` - 添加指标相关 schema
2. `app/api/integrations.py` - 添加指标管理端点
3. 添加资源监控配置端点
4. 测试验证

**影响文件:**
- `app/schemas/integration.py`
- `app/api/integrations.py`

**验证标准:**
- [ ] API 端点可正常访问
- [ ] CRUD 操作正常

---

### T030: 实现监控指标配置前端

**来源:** 问题5
**优先级:** P3 (扩展功能)
**预估:** 1.5h
**依赖:** T029
**状态:** ⏳ Pending

**任务描述:**
在资源详情页添加监控配置标签页。

**实施步骤:**
1. `frontend/src/views/Resources.vue` - 添加监控配置标签页
2. 选择关联的监控系统
3. 配置需要采集的指标
4. 测试验证

**影响文件:**
- `frontend/src/views/Resources.vue`

**验证标准:**
- [ ] 可配置资源监控
- [ ] 可选择指标

---

## Phase 3.1: 数据字典改名与调整 [优先级: P1]

### T031: 数据字典改名为全局配置

**来源:** 问题18
**优先级:** P1 (命名优化)
**预估:** 0.5h
**依赖:** T013
**状态:** ⏳ Pending

**任务描述:**
将"数据字典"改名为"全局配置"，更新菜单和页面标题。

**实施步骤:**
1. `frontend/src/components/Layout.vue` - 菜单项改名
2. `frontend/src/views/Dictionaries.vue` - 页面标题更新
3. `frontend/src/router/index.js` - 更新路由 meta title
4. 测试验证

**影响文件:**
- `frontend/src/components/Layout.vue`
- `frontend/src/views/Dictionaries.vue`
- `frontend/src/router/index.js`

**验证标准:**
- [ ] 菜单显示"全局配置"
- [ ] 页面标题正确

---

### T032: 全局配置字段调整

**来源:** 问题18
**优先级:** P1 (功能优化)
**预估:** 1h
**依赖:** T031
**状态:** ⏳ Pending

**任务描述:**
全局配置去掉"分类"字段，增加"名称"字段放在最前面。

**实施步骤:**
1. `app/models/dictionary.py` - 添加 `name` 字段
2. `app/schemas/dictionary.py` - 更新 schema
3. `app/api/dictionaries.py` - 增加按名称过滤参数
4. `frontend/src/views/Dictionaries.vue` - 表单和表格调整
5. 数据库迁移
6. 测试验证

**影响文件:**
- `app/models/dictionary.py`
- `app/schemas/dictionary.py`
- `app/api/dictionaries.py`
- `frontend/src/views/Dictionaries.vue`

**验证标准:**
- [ ] 名称字段在表单第一位
- [ ] 无分类字段
- [ ] 支持按名称过滤

---

## Phase 3.2: 伙伴接口调整 [优先级: P1]

### T033: 伙伴接口增加AKSK认证

**来源:** 问题19
**优先级:** P1 (功能扩展)
**预估:** 1h
**依赖:** T017
**状态:** ⏳ Pending

**任务描述:**
伙伴接口增加 AKSK 认证方式。

**实施步骤:**
1. `app/models/integration.py` - auth_type 支持 'aksk'
2. `app/api/integrations.py` - build_auth_headers 支持 AKSK
3. `frontend/src/views/Integrations.vue` - 添加 AKSK 表单选项
4. 测试验证

**影响文件:**
- `app/models/integration.py`
- `app/api/integrations.py`
- `frontend/src/views/Integrations.vue`

**验证标准:**
- [ ] 可选择 AKSK 认证方式
- [ ] 正确构建认证请求头

---

### T034: 伙伴接口字段调整

**来源:** 问题19
**优先级:** P1 (功能优化)
**预估:** 0.5h
**依赖:** T033
**状态:** ⏳ Pending

**任务描述:**
伙伴接口去掉"类型"字段，增加按名称过滤。

**实施步骤:**
1. `frontend/src/views/Integrations.vue` - 移除类型字段显示
2. 增加名称搜索过滤
3. 测试验证

**影响文件:**
- `frontend/src/views/Integrations.vue`

**验证标准:**
- [ ] 无类型字段
- [ ] 支持按名称过滤

---

## Phase 3.3: 巡检管理改进 [优先级: P1]

### T035: 巡检任务增加状态字段

**来源:** 问题15
**优先级:** P1 (功能扩展)
**预估:** 1h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
巡检任务增加状态（运行中/空闲）、上次运行时间、上次运行结果字段。

**实施步骤:**
1. `app/models/inspection.py` - 添加 status, last_run_at, last_run_status 字段
2. `app/schemas/inspection.py` - 更新 schema
3. `app/api/inspections.py` - 执行时更新状态
4. `frontend/src/views/Inspections.vue` - 表格展示新字段
5. 数据库迁移
6. 测试验证

**影响文件:**
- `app/models/inspection.py`
- `app/schemas/inspection.py`
- `app/api/inspections.py`
- `frontend/src/views/Inspections.vue`

**验证标准:**
- [ ] 任务状态显示正确
- [ ] 执行后状态更新

---

### T036: 去除巡检类型字段

**来源:** 问题15
**优先级:** P1 (功能简化)
**预估:** 0.5h
**依赖:** T035
**状态:** ⏳ Pending

**任务描述:**
去除巡检类型字段，资源选择时显示资源类型作为辅助信息。

**实施步骤:**
1. `app/models/inspection.py` - 移除 inspection_type 字段（可选保留）
2. `frontend/src/views/Inspections.vue` - 移除类型选择下拉框
3. 资源列表显示资源类型小字
4. 测试验证

**影响文件:**
- `app/models/inspection.py`
- `frontend/src/views/Inspections.vue`

**验证标准:**
- [ ] 无巡检类型选择
- [ ] 资源列表显示类型

---

### T037: 巡检资源选择UI改进

**来源:** 问题15
**优先级:** P1 (UI优化)
**预估:** 1h
**依赖:** T036
**状态:** ⏳ Pending

**任务描述:**
将资源选择穿梭框改为上下分布布局，减少横向长度。

**实施步骤:**
1. `frontend/src/views/Inspections.vue` - 重构资源选择组件
2. 使用两个列表框 + 上下移动按钮
3. 测试验证

**影响文件:**
- `frontend/src/views/Inspections.vue`

**验证标准:**
- [ ] 布局紧凑
- [ ] 操作方便

---

## Phase 3.4: 巡检结果改造 [优先级: P1]

### T038: 巡检结果改名为巡检记录

**来源:** 问题16
**优先级:** P1 (命名优化)
**预估:** 0.5h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
将"巡检结果"改名为"巡检记录"。

**实施步骤:**
1. `frontend/src/components/Layout.vue` - 菜单项改名
2. `frontend/src/router/index.js` - 更新路由 meta
3. 测试验证

**影响文件:**
- `frontend/src/components/Layout.vue`
- `frontend/src/router/index.js`

**验证标准:**
- [ ] 菜单显示"巡检记录"

---

### T039: 巡检记录字段与过滤调整

**来源:** 问题16
**优先级:** P1 (功能扩展)
**预估:** 1.5h
**依赖:** T038
**状态:** ⏳ Pending

**任务描述:**
巡检记录字段调整为：任务名称、所属系统、所属环境、任务状态、开始时间、结束时间；增加过滤条件。

**实施步骤:**
1. `app/schemas/inspection.py` - 调整 InspectionResultResponse 字段
2. `app/api/inspections.py` - 增加过滤参数
3. `frontend/src/views/Results.vue` - 重构页面
4. 修正执行时间时区显示
5. 测试验证

**影响文件:**
- `app/schemas/inspection.py`
- `app/api/inspections.py`
- `frontend/src/views/Results.vue`

**验证标准:**
- [ ] 字段正确显示
- [ ] 过滤功能正常
- [ ] 时间显示正确

---

### T040: 巡检记录详情页重设计

**来源:** 问题16
**优先级:** P1 (UI优化)
**预估:** 1h
**依赖:** T039
**状态:** ⏳ Pending

**任务描述:**
重新设计巡检记录详情展示页。

**实施步骤:**
1. `frontend/src/views/Results.vue` - 重构详情弹窗
2. 展示完整的巡检结果信息
3. 测试验证

**影响文件:**
- `frontend/src/views/Results.vue`

**验证标准:**
- [ ] 详情展示清晰
- [ ] 信息完整

---

## Phase 3.5: 告警阈值UI重设计 [优先级: P1]

### T041: 告警阈值双层级配置UI

**来源:** 问题17
**优先级:** P1 (UI重设计)
**预估:** 2h
**依赖:** T026
**状态:** ⏳ Pending

**任务描述:**
重新设计告警阈值配置界面，采用双层级方案，每个级别可独立启用/禁用。

**设计方案:**
```
┌─────────────────────────────────────────┐
│ 告警阈值配置                              │
├─────────────────────────────────────────┤
│                                          │
│  ⚠️ 警告级别  [启用开关]                   │
│     当值 ≥ [____70____] 时触发警告        │
│                                          │
│  🔴 严重级别  [启用开关]                   │
│     当值 ≥ [____90____] 时触发严重告警    │
│                                          │
└─────────────────────────────────────────┘
```

**实施步骤:**
1. `frontend/src/views/AlertRules.vue` - 重构阈值配置组件
2. 使用开关控制级别启用状态
3. 输入框宽度调整，确保数值显示完整
4. 测试验证

**影响文件:**
- `frontend/src/views/AlertRules.vue`

**验证标准:**
- [ ] 双层级布局清晰
- [ ] 开关功能正常
- [ ] 数值显示完整

---

## Phase 3.6: 首页与系统筛选 [优先级: P1]

### T042: 首页环境总数修复

**来源:** 问题1
**优先级:** P1 (数据修复)
**预估:** 0.5h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
修复首页环境总数显示不正确的问题。

**实施步骤:**
1. `frontend/src/views/Dashboard.vue` - 检查 loadStats 方法
2. 确保 getEnvironments() 获取所有环境
3. 测试验证

**影响文件:**
- `frontend/src/views/Dashboard.vue`

**验证标准:**
- [ ] 环境总数正确

---

### T043: 系统筛选功能验证

**来源:** 问题4、问题9
**优先级:** P1 (功能验证)
**预估:** 0.5h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
验证系统筛选功能是否正常工作，其他页面移除顶部筛选。

**实施步骤:**
1. 验证首页系统筛选影响资源统计
2. 确认其他页面在页面内增加系统过滤
3. 测试验证

**影响文件:**
- `frontend/src/views/Dashboard.vue`
- 其他页面

**验证标准:**
- [ ] 系统筛选功能正常

---

### T044: 数据库类型重复修复

**来源:** 问题11
**优先级:** P0 (Bug修复)
**预估:** 0.5h
**依赖:** 无
**状态:** ⏳ Pending

**任务描述:**
修复添加资源时数据库类型出现两个选项的问题。

**实施步骤:**
1. `frontend/src/views/Resources.vue` - 检查数据库类型选项
2. 清理重复选项
3. 测试验证

**影响文件:**
- `frontend/src/views/Resources.vue`

**验证标准:**
- [ ] 数据库类型选项唯一

---

## 附录: 执行建议

### 并行执行建议

以下任务可并行执行（无依赖）:
- T001、T002、T044 (Bug修复)
- T003、T005 (资源模型增强)
- T006-T010、T042、T043 (UI调整)
- T011、T015 (数据模型创建)
- T031、T033、T038 (改名任务)
- T035、T039 (巡检字段扩展)

### 执行顺序建议

```
Week 1: Bug修复 + UI基础调整 ≈ 4h
Week 2: 数据模型增强 + 数据字典/伙伴接口 ≈ 10h
Week 3: 巡检管理改进 + 告警阈值重设计 ≈ 8h
Week 4: 监控指标配置 + 验收测试 ≈ 4h + 验收
```

### 验收测试清单

- [ ] 所有 Bug 已修复并验证
- [ ] UI 调整完成，视觉效果符合预期
- [ ] 数据字典功能正常
- [ ] 伙伴接口功能正常，连接测试通过
- [ ] SSH 连接使用数据字典配置
- [ ] 巡检任务可选择多个资源
- [ ] 告警规则支持多级别阈值
- [ ] 监控指标配置正常
- [ ] 所有新增功能有对应测试