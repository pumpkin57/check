"""
调度器核心测试
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from app.core.scheduler import (
    SchedulerService,
    execute_inspection_task,
    get_scheduler
)
from app.plugins.base import MetricStatus, Metric, InspectionResult


@pytest.fixture
def mock_scheduler():
    """创建 Mock APScheduler"""
    scheduler = MagicMock()
    scheduler.running = True
    return scheduler


@pytest.fixture
def mock_task():
    """创建 Mock 巡检任务"""
    task = Mock()
    task.id = 1
    task.name = "test-task"
    task.resource_id = 1
    task.inspection_type = "host_check"
    task.schedule = "0 2 * * *"
    task.enabled = True
    return task


@pytest.fixture
def mock_resource():
    """创建 Mock 资源"""
    resource = Mock()
    resource.id = 1
    resource.name = "test-server"
    resource.type = "host"
    resource.host = "192.168.1.100"
    resource.port = 22
    resource.credentials = {"username": "root", "password": "test"}
    resource.tags = {}
    return resource


@pytest.fixture
def mock_inspection_result():
    """创建 Mock 巡检结果"""
    return InspectionResult(
        resource_id=1,
        resource_name="test-server",
        resource_type="host",
        status=MetricStatus.NORMAL,
        metrics=[Metric(name="cpu_usage", value=50, unit="%")],
        message="巡检正常",
        duration=100
    )


class TestSchedulerService:
    """调度器服务测试类"""

    def test_initialization(self):
        """测试调度器初始化"""
        service = SchedulerService()
        assert service._scheduler is None
        assert service._started is False
        assert service.is_running is False

    def test_start(self):
        """测试启动调度器"""
        service = SchedulerService()

        with patch('app.core.scheduler.BackgroundScheduler') as mock_bg_scheduler:
            mock_instance = MagicMock()
            mock_instance.running = True
            mock_bg_scheduler.return_value = mock_instance

            service.start()

            assert service._started is True
            assert service._scheduler is not None
            mock_instance.start.assert_called_once()

    def test_start_already_started(self):
        """测试重复启动调度器"""
        service = SchedulerService()
        service._started = True
        service._scheduler = MagicMock()

        # 重复启动不应抛出异常
        service.start()
        assert service._started is True

    def test_stop(self):
        """测试停止调度器"""
        service = SchedulerService()
        service._started = True
        service._scheduler = MagicMock()

        service.stop()

        assert service._started is False
        service._scheduler.shutdown.assert_called_once_with(wait=False)

    def test_stop_not_started(self):
        """测试停止未启动的调度器"""
        service = SchedulerService()

        # 停止未启动的调度器不应抛出异常
        service.stop()

    def test_add_job(self, mock_task):
        """测试添加任务"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True

        job_id = service.add_job(mock_task)

        assert job_id == "inspection_task_1"
        service._scheduler.add_job.assert_called_once()

    def test_add_job_no_scheduler(self, mock_task):
        """测试未初始化时添加任务"""
        service = SchedulerService()

        with pytest.raises(RuntimeError, match="调度器未初始化"):
            service.add_job(mock_task)

    def test_add_job_no_schedule(self, mock_task):
        """测试添加没有调度配置的任务"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True
        mock_task.schedule = None

        with pytest.raises(ValueError, match="没有配置调度表达式"):
            service.add_job(mock_task)

    def test_add_job_invalid_cron(self, mock_task):
        """测试添加无效 cron 表达式的任务"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True
        mock_task.schedule = "invalid cron"

        with pytest.raises(Exception):
            service.add_job(mock_task)

    def test_remove_job(self):
        """测试移除任务"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True

        service.remove_job("inspection_task_1")

        service._scheduler.remove_job.assert_called_once_with("inspection_task_1")

    def test_remove_job_not_found(self):
        """测试移除不存在的任务"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True

        from apscheduler.jobstores.base import JobLookupError
        service._scheduler.remove_job.side_effect = JobLookupError("job not found")

        # 不应抛出异常，只记录警告
        service.remove_job("inspection_task_999")

    def test_remove_job_no_scheduler(self):
        """测试未初始化时移除任务"""
        service = SchedulerService()

        with pytest.raises(RuntimeError, match="调度器未初始化"):
            service.remove_job("inspection_task_1")

    def test_update_job_enabled(self, mock_task):
        """测试更新启用的任务"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True

        service.update_job(mock_task)

        # 应该尝试添加任务
        service._scheduler.add_job.assert_called_once()

    def test_update_job_disabled(self, mock_task):
        """测试更新禁用的任务"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True
        mock_task.enabled = False

        service.update_job(mock_task)

        # 禁用任务不应添加到调度器
        service._scheduler.add_job.assert_not_called()

    def test_reload_jobs(self, mock_task):
        """测试重载所有任务"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True

        # 模拟已存在的任务
        existing_job = MagicMock()
        existing_job.id = "inspection_task_old"
        service._scheduler.get_jobs.return_value = [existing_job]

        with patch('app.core.scheduler.SyncSessionLocal') as mock_session:
            mock_db = MagicMock()
            mock_session.return_value = mock_db
            mock_db.query.return_value.filter.return_value.all.return_value = [mock_task]

            service.reload_jobs()

            # 应该移除旧任务，添加新任务
            service._scheduler.remove_job.assert_called()
            service._scheduler.add_job.assert_called_once()

    def test_reload_jobs_no_scheduler(self):
        """测试未初始化时重载任务"""
        service = SchedulerService()

        with pytest.raises(RuntimeError, match="调度器未初始化"):
            service.reload_jobs()

    def test_get_jobs(self):
        """测试获取所有任务"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True

        mock_job = MagicMock()
        mock_job.id = "inspection_task_1"
        mock_job.name = "test-task"
        mock_job.next_run_time = datetime(2024, 1, 1, 2, 0, 0)
        mock_job.trigger = "cron"
        service._scheduler.get_jobs.return_value = [mock_job]

        jobs = service.get_jobs()

        assert len(jobs) == 1
        assert jobs[0]["id"] == "inspection_task_1"
        assert jobs[0]["name"] == "test-task"

    def test_get_jobs_no_scheduler(self):
        """测试未初始化时获取任务"""
        service = SchedulerService()

        jobs = service.get_jobs()

        assert jobs == []

    def test_is_running(self):
        """测试检查调度器运行状态"""
        service = SchedulerService()

        # 未启动
        assert service.is_running is False

        # 已启动但调度器未运行
        service._started = True
        service._scheduler = MagicMock()
        service._scheduler.running = False
        assert service.is_running is False

        # 已启动且调度器运行中
        service._scheduler.running = True
        assert service.is_running is True


class TestExecuteInspectionTask:
    """任务执行函数测试类"""

    def test_execute_task_success(self, mock_task, mock_resource, mock_inspection_result):
        """测试成功执行任务"""
        with patch('app.core.scheduler.SyncSessionLocal') as mock_session, \
             patch('app.core.scheduler.get_inspector') as mock_get_inspector:

            mock_db = MagicMock()
            mock_session.return_value = mock_db

            # 模拟查询返回
            mock_db.query.return_value.filter.return_value.first.side_effect = [
                mock_task,  # 第一次查询返回 task
                mock_resource  # 第二次查询返回 resource
            ]

            # 模拟 inspector
            mock_inspector = MagicMock()
            mock_inspector.inspect_resource.return_value = mock_inspection_result
            mock_get_inspector.return_value = mock_inspector

            # 执行
            execute_inspection_task(1)

            # 验证
            mock_inspector.inspect_resource.assert_called_once_with(
                resource=mock_resource,
                plugin_name=mock_task.inspection_type
            )
            mock_db.add.assert_called_once()
            mock_db.commit.assert_called_once()

    def test_execute_task_not_found(self):
        """测试任务不存在"""
        with patch('app.core.scheduler.SyncSessionLocal') as mock_session:
            mock_db = MagicMock()
            mock_session.return_value = mock_db

            # 模拟任务不存在
            mock_db.query.return_value.filter.return_value.first.return_value = None

            # 执行不应抛出异常
            execute_inspection_task(999)

            # 不应添加结果
            mock_db.add.assert_not_called()

    def test_execute_task_disabled(self, mock_task):
        """测试禁用的任务不执行"""
        mock_task.enabled = False

        with patch('app.core.scheduler.SyncSessionLocal') as mock_session, \
             patch('app.core.scheduler.get_inspector') as mock_get_inspector:

            mock_db = MagicMock()
            mock_session.return_value = mock_db

            # 模拟查询返回禁用任务
            mock_db.query.return_value.filter.return_value.first.return_value = mock_task

            # 执行
            execute_inspection_task(1)

            # 不应调用 inspector
            mock_get_inspector.assert_not_called()

    def test_execute_task_resource_not_found(self, mock_task):
        """测试资源不存在"""
        with patch('app.core.scheduler.SyncSessionLocal') as mock_session:
            mock_db = MagicMock()
            mock_session.return_value = mock_db

            # 模拟任务存在但资源不存在
            def mock_query_first(model):
                query_mock = MagicMock()
                filter_mock = MagicMock()
                query_mock.filter.return_value = filter_mock
                if model.__name__ == 'InspectionTask':
                    filter_mock.first.return_value = mock_task
                else:
                    filter_mock.first.return_value = None
                return query_mock

            mock_db.query.return_value.filter.return_value.first.side_effect = [
                mock_task,  # 返回 task
                None  # 返回 resource = None
            ]

            # 执行不应抛出异常
            execute_inspection_task(1)

    def test_execute_task_exception(self, mock_task, mock_resource):
        """测试任务执行异常处理"""
        with patch('app.core.scheduler.SyncSessionLocal') as mock_session, \
             patch('app.core.scheduler.get_inspector') as mock_get_inspector:

            mock_db = MagicMock()
            mock_session.return_value = mock_db

            # 模拟查询返回
            mock_db.query.return_value.filter.return_value.first.side_effect = [
                mock_task,
                mock_resource,
                mock_task  # 异常处理时再次查询
            ]

            # 模拟 inspector 抛出异常
            mock_inspector = MagicMock()
            mock_inspector.inspect_resource.side_effect = RuntimeError("测试异常")
            mock_get_inspector.return_value = mock_inspector

            # 执行不应抛出异常
            execute_inspection_task(1)

            # 应该回滚
            mock_db.rollback.assert_called()


class TestGetScheduler:
    """测试全局调度器实例获取"""

    def test_get_scheduler_singleton(self):
        """测试获取单例实例"""
        import app.core.scheduler as scheduler_module
        scheduler_module._scheduler = None  # 重置全局实例

        scheduler1 = get_scheduler()
        scheduler2 = get_scheduler()

        assert scheduler1 is scheduler2
        assert isinstance(scheduler1, SchedulerService)

    def test_get_scheduler_creates_new_instance(self):
        """测试首次获取创建新实例"""
        import app.core.scheduler as scheduler_module
        scheduler_module._scheduler = None  # 重置全局实例

        scheduler = get_scheduler()

        assert scheduler is not None
        assert isinstance(scheduler, SchedulerService)


class TestCronTrigger:
    """Cron 触发器测试"""

    def test_valid_cron_expressions(self):
        """测试有效的 cron 表达式"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True

        valid_crons = [
            "0 2 * * *",      # 每天凌晨2点
            "*/5 * * * *",    # 每5分钟
            "0 9-17 * * 1-5", # 工作日9-17点每小时
            "0 0 1 * *",      # 每月1号凌晨
        ]

        mock_task = Mock()
        mock_task.id = 1
        mock_task.name = "test-task"
        mock_task.resource_id = 1
        mock_task.inspection_type = "host_check"
        mock_task.enabled = True

        for cron in valid_crons:
            mock_task.schedule = cron
            job_id = service.add_job(mock_task)
            assert job_id == "inspection_task_1"
            service._scheduler.add_job.assert_called()

    def test_invalid_cron_expression(self):
        """测试无效的 cron 表达式"""
        service = SchedulerService()
        service._scheduler = MagicMock()
        service._started = True

        mock_task = Mock()
        mock_task.id = 1
        mock_task.name = "test-task"
        mock_task.resource_id = 1
        mock_task.inspection_type = "host_check"
        mock_task.enabled = True
        mock_task.schedule = "invalid"

        with pytest.raises(Exception):
            service.add_job(mock_task)